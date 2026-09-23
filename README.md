# CAPACITY CONNECT — SIH26075

A SIH-level prototype for a centralized training and capacity-building platform.

## Stack
- Frontend: HTML5, CSS3, JavaScript
- Backend: Python Flask
- Database: MySQL
- Authentication: Flask session + password hashing
- Architecture: REST-ready modular Flask application

## Main modules
1. Secure signup/login
2. Trainee dashboard and professional profile
3. Course enrollment
4. Learning resources
5. Subject-wise MCQ assessment and scoring
6. Trainer dashboard
7. Trainer course creation
8. Questionnaires with deadlines
9. Trainer learning library
10. Admin approval and role management
11. Admin analytics
12. Homepage announcements and achievements
13. Competency mapping / trainer matching foundation
14. Responsive UI

## Setup

### 1. Install Python packages
```bash
pip install -r requirements.txt
```

### 2. Create database
Open MySQL Workbench and run `schema.sql`.

### 3. Configure database
Open `app.py` and change:
- YOUR_MYSQL_PASSWORD
- app.secret_key

### 4. Create Admin
Generate a hash:
```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('Admin@123'))"
```
Copy the output into the commented INSERT statement in `schema.sql`, uncomment it, and run it.

### 5. Run
```bash
python app.py
```
Open:
http://127.0.0.1:5000

## Demo flow
Admin approves new Trainer/Trainee accounts.
Trainer creates a course → adds resources → creates MCQs.
Trainee completes profile → enrolls → studies → attempts assessment.
Admin monitors users, courses, enrollments and assessments.

## SIH next-level extensions
- JWT/SSO/OAuth2
- Cloud object storage for videos/PDFs
- Real file upload + virus scanning
- Redis/Celery for notifications
- PostgreSQL for production
- Weighted competency graph
- AI-based skill-gap analysis
- Automated trainer recommendation
- Certificate PDF generation with QR verification
- Audit logs and role-permission matrix
- Docker + CI/CD + cloud deployment
