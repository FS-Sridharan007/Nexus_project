# D:\Nexus\app\services\scoring.py
def calculate_score(application):
    from ..models import Student, Internship  # Relative import
    try:
        student = application.student
        internship = application.internship

        # Proficiency Score (Cosine similarity stub - replace with sentence-transformers)
        proficiency = 0.85 if student and internship and "AI" in internship.title and "AI" in student.resume_text else 0.2

        # Structured Skills Score (Match count)
        required_skills = [s.skill.name for s in getattr(internship, 'required_skills', []) if s.is_must_have]
        student_skills = student.resume_text.split() if student and student.resume_text else []
        structured_skills = len(set(required_skills) & set(student_skills)) / len(required_skills) if required_skills else 0.0

        # Accolades Score (Cert match)
        prioritized_certs = [c.certification.name for c in getattr(internship.company, 'prioritized_certs', [])] if internship and internship.company else []
        student_certs = [c.certification.name for c in getattr(student, 'uploaded_certs', [])] if student else []
        accolades = len(set(prioritized_certs) & set(student_certs)) / len(prioritized_certs) if prioritized_certs else 0.0

        # Validation Score (Stub - implement plugins later)
        validation = 0.5  # Placeholder

        # Affirmative Action Bonus
        affirmative_action = getattr(student, 'affirmative_action_bonus', 0.0) if student else 0.0

        # Weights (admin-tunable, hardcoded for now)
        weights = {"W1": 0.3, "W2": 0.2, "W3": 0.2, "W4": 0.2, "W5": 0.1}
        final_score = (proficiency * weights["W1"]) + (structured_skills * weights["W2"]) + \
                      (accolades * weights["W3"]) + (validation * weights["W4"]) + \
                      (affirmative_action * weights["W5"])

        return final_score
    except AttributeError:
        return 0.0

def update_application_score(application_id):
    from ..models import Application, db  # Relative import
    application = Application.query.get_or_404(application_id)
    score = calculate_score(application)
    application.final_score = score
    db.session.commit()
    return score