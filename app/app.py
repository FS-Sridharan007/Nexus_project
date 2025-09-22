import os
from flask import Flask, request, jsonify
from dotenv import load_dotenv
from services.scoring import calculate_score, update_application_score  # Corrected import
from models import db, Student, Company, Internship, Application, Certification, Skill
from datetime import date, datetime
import numpy as np  # For simulating vector operations

# Load environment variables (e.g., DATABASE_URL)
load_dotenv()

app = Flask(__name__)

# --- Configuration ---
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://postgres:root@localhost:5432/nexus_db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your_super_secret_key_here')  # Replace with a strong key!

# Initialize SQLAlchemy
db.init_app(app)

# --- Database Initialization (for development/testing) ---
# Create tables if they don't exist
with app.app_context():
    db.create_all()

@app.route('/')
def hello_world():
    return 'Project Nexus Backend is Running!'

# --- Example API Endpoints ---

@app.route('/student/register', methods=['POST'])
def student_registration():
    data = request.json
    name = data.get('name')
    email = data.get('email')
    password = data.get('password')
    resume_text = data.get('resume_text')
    gender = data.get('gender')
    community = data.get('community')
    geographic_location = data.get('geographic_location')

    if not all([name, email, password]):
        return jsonify({"message": "Missing required fields"}), 400

    if Student.query.filter_by(email=email).first():
        return jsonify({"message": "Student with this email already exists"}), 409

    dummy_profile_vector = np.random.rand(384).tolist()
    affirmative_action_bonus = 1.0 if gender == 'Female' and community == 'Rural' else 0.0

    new_student = Student(
        name=name,
        email=email,
        password_hash=password,  # Handled by PasswordType in models.py
        resume_text=resume_text,
        profile_vector=dummy_profile_vector,
        affirmative_action_bonus=affirmative_action_bonus,
        gender=gender,
        community=community,
        geographic_location=geographic_location
    )
    db.session.add(new_student)
    db.session.commit()

    return jsonify({"message": "Student registered successfully", "student_id": new_student.id}), 201

@app.route('/company/register', methods=['POST'])
def register_company():
    data = request.json
    name = data.get('name')
    email = data.get('email')
    description = data.get('description')
    industry = data.get('industry')

    if not all([name, email]):
        return jsonify({"message": "Name and email required"}), 400

    if Company.query.filter_by(email=email).first():
        return jsonify({"message": "Company already exists"}), 409

    new_company = Company(
        name=name,
        email=email,
        description=description,
        industry=industry
    )
    db.session.add(new_company)
    db.session.commit()
    return jsonify({"message": "Company registered", "company_id": new_company.id}), 201

@app.route('/company/create_internship', methods=['POST'])
def create_internship():
    data = request.json
    company_id = data.get('company_id')
    title = data.get('title')
    description = data.get('description')
    location = data.get('location')
    deadline_date_str = data.get('deadline_date')
    required_skills_data = data.get('required_skills', [])
    validation_plugins_data = data.get('validation_plugins', [])

    if not all([company_id, title, description, deadline_date_str]):
        return jsonify({"message": "Missing required fields"}), 400

    company = Company.query.get(company_id)
    if not company:
        return jsonify({"message": "Company not found"}), 404

    try:
        deadline_date = datetime.strptime(deadline_date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"message": "Invalid deadline_date format. Use YYYY-MM-DD"}), 400

    dummy_job_vector = np.random.rand(384).tolist()

    new_internship = Internship(
        company_id=company_id,
        title=title,
        description=description,
        location=location,
        deadline_date=deadline_date,
        job_vector=dummy_job_vector
    )
    db.session.add(new_internship)
    db.session.commit()

    for skill_data in required_skills_data:
        skill_name = skill_data['name']
        is_must_have = skill_data['is_must_have']
        skill = Skill.query.filter_by(name=skill_name).first()
        if not skill:
            skill = Skill(name=skill_name)
            db.session.add(skill)
            db.session.commit()
        from models import InternshipRequiredSkill
        db.session.add(InternshipRequiredSkill(internship_id=new_internship.id, skill_id=skill.id, is_must_have=is_must_have))

    for plugin_data in validation_plugins_data:
        plugin_name = plugin_data['name']
        plugin_config = plugin_data.get('config')
        from models import InternshipValidationPlugin
        db.session.add(InternshipValidationPlugin(internship_id=new_internship.id, plugin_name=plugin_name, plugin_config=plugin_config))

    db.session.commit()

    return jsonify({"message": "Internship created successfully", "internship_id": new_internship.id}), 201

@app.route('/internships', methods=['GET'])
def get_internships():
    internships = Internship.query.filter_by(is_active=True).all()
    output = []
    for internship in internships:
        output.append({
            "id": internship.id,
            "company_name": internship.company.name,
            "title": internship.title,
            "description": internship.description,
            "location": internship.location,
            "deadline": internship.deadline_date.isoformat()
        })
    return jsonify(output)

@app.route('/student/<int:student_id>', methods=['GET'])
def get_student(student_id):
    student = Student.query.get_or_404(student_id)
    return jsonify({
        "id": student.id,
        "name": student.name,
        "email": student.email,
        "affirmative_action_bonus": student.affirmative_action_bonus
    })

@app.route('/student/<int:student_id>', methods=['PUT'])
def update_student(student_id):
    student = Student.query.get_or_404(student_id)
    data = request.json
    student.name = data.get('name', student.name)
    student.resume_text = data.get('resume_text', student.resume_text)
    db.session.commit()
    return jsonify({"message": "Student updated", "student_id": student.id})

@app.route('/student/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    student.is_active = False  # Soft delete
    db.session.commit()
    return jsonify({"message": "Student deactivated"})

@app.route('/internship/<int:internship_id>', methods=['GET'])
def get_internship(internship_id):
    internship = Internship.query.get_or_404(internship_id)
    return jsonify({
        "id": internship.id,
        "title": internship.title,
        "description": internship.description,
        "location": internship.location,
        "required_skills": [{"name": s.skill.name, "is_must_have": s.is_must_have} for s in internship.required_skills]
    })

@app.route('/application/<int:application_id>/score', methods=['POST'])
def calculate_application_score(application_id):
    score = update_application_score(application_id)
    return jsonify({"application_id": application_id, "final_score": score})

@app.route('/apply', methods=['POST'])
def apply_internship():
    data = request.json
    student_id = data.get('student_id')
    internship_id = data.get('internship_id')
    location = data.get('location')

    if not all([student_id, internship_id, location]):
        return jsonify({"message": "Missing required fields"}), 400

    student = Student.query.get_or_404(student_id)
    internship = Internship.query.get_or_404(internship_id)

    if Application.query.filter_by(student_id=student_id, internship_id=internship_id).first():
        return jsonify({"message": "Already applied"}), 409

    new_application = Application(student_id=student_id, internship_id=internship_id)
    db.session.add(new_application)
    db.session.commit()
    return jsonify({"message": "Applied successfully", "application_id": new_application.id}), 201

@app.route('/allocate/<int:internship_id>', methods=['POST'])
def allocate_internship(internship_id):
    internship = Internship.query.get_or_404(internship_id)
    applications = Application.query.filter_by(internship_id=internship_id, status='Pending').all()

    # Calculate scores
    for app in applications:
        app.final_score = calculate_score(app)
    db.session.commit()

    # Sort and allocate top N (capacity)
    applications.sort(key=lambda x: x.final_score, reverse=True)
    capacity = 5  # Hardcoded for now, replace with internship.capacity
    for i, app in enumerate(applications[:capacity]):
        app.status = 'Allocated'
        app.is_allocated = True
    db.session.commit()

    return jsonify({"message": f"Allocated {min(capacity, len(applications))} students"})

# --- Run the App ---
if __name__ == '__main__':
    app.run(debug=True)