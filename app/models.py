import os
from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Date, Boolean, REAL, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy_utils import PasswordType # For hashed passwords

db = SQLAlchemy()

# Define a custom type for pgvector
# You'll need to define how pgvector arrays are handled.
# This is a simplified example; a real implementation might use a dedicated library
# like 'sqlalchemy-pgvector' if available, or custom type handling.
# For now, we'll store it as an array of floats directly for simplicity,
# assuming the DB driver handles it.
# In production, consider a proper SQLAlchemy-PGVector integration.
from sqlalchemy.types import TypeDecorator, ARRAY, Float
class Vector(TypeDecorator):
    impl = ARRAY(Float)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            # Ensure it's a list/tuple of floats for the DB
            return list(value)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            # Convert back to a more appropriate Python type if needed (e.g., numpy array)
            return value
        return value

# Example of a simplified Vector type for this code.
# For full pgvector support in SQLAlchemy, look into libraries specifically for it.
# For 'VECTOR(384)' in postgres, the DB driver usually expects a python list/tuple of floats.
# So, ARRAY(Float) is a good starting point if a dedicated type is not used.
# If using the 'pgvector' python library with psycopg2, you might register an adapter.

class Student(db.Model):
    __tablename__ = 'students'
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(PasswordType(schemes=['pbkdf2_sha512']), nullable=False) # Hashed password
    resume_text = Column(Text)
    profile_vector = Column(Vector(384)) # Stores the embedding vector
    affirmative_action_bonus = Column(REAL, default=0.0)
    gender = Column(String(50))
    community = Column(String(100))
    geographic_location = Column(String(100))
    registration_date = Column(DateTime(timezone=True), default=datetime.utcnow)

    applications = relationship('Application', back_populates='student')
    uploaded_certs = relationship('StudentUploadedCert', back_populates='student')

class Company(db.Model):
    __tablename__ = 'companies'
    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    description = Column(Text)
    industry = Column(String(100))
    registration_date = Column(DateTime(timezone=True), default=datetime.utcnow)

    internships = relationship('Internship', back_populates='company')
    prioritized_certs = relationship('CompanyPrioritizedCert', back_populates='company')

class Internship(db.Model):
    __tablename__ = 'internships'
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey('companies.id'), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    location = Column(String(255))
    stipend_min = Column(Integer)
    stipend_max = Column(Integer)
    duration_months = Column(Integer)
    deadline_date = Column(Date, nullable=False)
    posting_date = Column(DateTime(timezone=True), default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    job_vector = Column(Vector(384)) # Embedding for the job description

    company = relationship('Company', back_populates='internships')
    applications = relationship('Application', back_populates='internship')
    required_skills = relationship('InternshipRequiredSkill', back_populates='internship')
    validation_plugins = relationship('InternshipValidationPlugin', back_populates='internship')


class Application(db.Model):
    __tablename__ = 'applications'
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey('students.id'), nullable=False)
    internship_id = Column(Integer, ForeignKey('internships.id'), nullable=False)
    application_date = Column(DateTime(timezone=True), default=datetime.utcnow)
    status = Column(String(50), default='Pending')
    final_score = Column(REAL)
    is_allocated = Column(Boolean, default=False)

    __table_args__ = (UniqueConstraint('student_id', 'internship_id', name='_student_internship_uc'),)

    student = relationship('Student', back_populates='applications')
    internship = relationship('Internship', back_populates='applications')
    scores = relationship('ApplicationScore', back_populates='application', uselist=False) # One-to-one


class Certification(db.Model):
    __tablename__ = 'certifications'
    id = Column(Integer, primary_key=True)
    name = Column(String(255), unique=True, nullable=False)
    provider = Column(String(255))

    company_priorities = relationship('CompanyPrioritizedCert', back_populates='certification')
    student_uploads = relationship('StudentUploadedCert', back_populates='certification')

class CompanyPrioritizedCert(db.Model):
    __tablename__ = 'company_prioritized_certs'
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey('companies.id'), nullable=False)
    certification_id = Column(Integer, ForeignKey('certifications.id'), nullable=False)
    priority = Column(Integer, default=1)

    __table_args__ = (UniqueConstraint('company_id', 'certification_id', name='_company_cert_uc'),)

    company = relationship('Company', back_populates='prioritized_certs')
    certification = relationship('Certification', back_populates='company_priorities')

class StudentUploadedCert(db.Model):
    __tablename__ = 'student_uploaded_certs'
    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey('students.id'), nullable=False)
    certification_id = Column(Integer, ForeignKey('certifications.id'), nullable=False)
    proof_url = Column(String(500))
    issue_date = Column(Date)
    expiry_date = Column(Date)
    is_validated = Column(Boolean, default=False)

    __table_args__ = (UniqueConstraint('student_id', 'certification_id', name='_student_uploaded_cert_uc'),)

    student = relationship('Student', back_populates='uploaded_certs')
    certification = relationship('Certification', back_populates='student_uploads')

class Skill(db.Model):
    __tablename__ = 'skills'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)

    internship_requirements = relationship('InternshipRequiredSkill', back_populates='skill')

class InternshipRequiredSkill(db.Model):
    __tablename__ = 'internship_required_skills'
    id = Column(Integer, primary_key=True)
    internship_id = Column(Integer, ForeignKey('internships.id'), nullable=False)
    skill_id = Column(Integer, ForeignKey('skills.id'), nullable=False)
    is_must_have = Column(Boolean, nullable=False) # TRUE for Must-Have, FALSE for Good-to-Have

    __table_args__ = (UniqueConstraint('internship_id', 'skill_id', name='_internship_skill_uc'),)

    internship = relationship('Internship', back_populates='required_skills')
    skill = relationship('Skill', back_populates='internship_requirements')

class InternshipValidationPlugin(db.Model):
    __tablename__ = 'internship_validation_plugins'
    id = Column(Integer, primary_key=True)
    internship_id = Column(Integer, ForeignKey('internships.id'), nullable=False)
    plugin_name = Column(String(100), nullable=False)
    plugin_config = Column(JSONB) # Store JSON configuration for the plugin

    internship = relationship('Internship', back_populates='validation_plugins')

class ApplicationScore(db.Model):
    __tablename__ = 'application_scores'
    id = Column(Integer, primary_key=True)
    application_id = Column(Integer, ForeignKey('applications.id'), nullable=False, unique=True) # One-to-one with Application
    proficiency_score = Column(REAL)
    structured_skill_score = Column(REAL)
    accolade_score = Column(REAL)
    validation_score = Column(REAL)
    affirmative_action_bonus = Column(REAL)
    final_calculated_score = Column(REAL)
    calculation_date = Column(DateTime(timezone=True), default=datetime.utcnow)

    application = relationship('Application', back_populates='scores')