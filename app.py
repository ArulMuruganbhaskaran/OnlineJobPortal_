import os
from flask import Flask
from flask_login import LoginManager
from models import db, User
from config import Config

login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from routes.auth        import auth_bp
    from routes.seeker      import seeker_bp
    from routes.employer    import employer_bp
    from routes.admin       import admin_bp
    from routes.main        import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp,     url_prefix='/auth')
    app.register_blueprint(seeker_bp,   url_prefix='/seeker')
    app.register_blueprint(employer_bp, url_prefix='/employer')
    app.register_blueprint(admin_bp,    url_prefix='/admin')

    with app.app_context():
        db.create_all()
        _seed_data()

    return app


def _seed_data():
    """Seed demo data on first run."""
    from models import User, Employer, Job, Notification
    from datetime import datetime, timedelta

    if User.query.count() > 0:
        return  # already seeded

    # Admin
    admin = User(name='Admin User', email='admin@jobportal.com', role='admin',
                 phone='9000000001', location='Chennai', bio='System Administrator')
    admin.set_password('admin123')
    db.session.add(admin)

    # Job Seeker 1
    s1 = User(name='Arjun Kumar', email='arjun@example.com', role='seeker',
              phone='9876543210', location='Chennai, Tamil Nadu',
              bio='Passionate software engineer with 2 years of experience.',
              skills='Python, Flask, Django, SQL, JavaScript')
    s1.set_password('seeker123')
    db.session.add(s1)

    # Job Seeker 2
    s2 = User(name='Priya Sharma', email='priya@example.com', role='seeker',
              phone='9123456780', location='Bangalore, Karnataka',
              bio='Data analyst specializing in visualization and reporting.',
              skills='Python, R, Tableau, SQL, Excel')
    s2.set_password('seeker123')
    db.session.add(s2)

    # Employer user 1
    e1_user = User(name='Ravi Menon', email='ravi@techcorp.com', role='employer',
                   phone='9988776655', location='Hyderabad')
    e1_user.set_password('employer123')
    db.session.add(e1_user)

    # Employer user 2
    e2_user = User(name='Sunita Patel', email='hr@nexgen.in', role='employer',
                   phone='9911223344', location='Mumbai')
    e2_user.set_password('employer123')
    db.session.add(e2_user)

    db.session.flush()

    # Employer profiles
    emp1 = Employer(user_id=e1_user.id, company_name='TechCorp Solutions',
                    company_email='hr@techcorp.com', website='https://techcorp.com',
                    industry='Information Technology', company_size='200-500',
                    description='Leading IT services company specializing in enterprise solutions.',
                    location='Hyderabad, Telangana', is_verified=True)
    db.session.add(emp1)

    emp2 = Employer(user_id=e2_user.id, company_name='NexGen Innovations',
                    company_email='hr@nexgen.in', website='https://nexgen.in',
                    industry='Product & Startups', company_size='50-200',
                    description='Innovative startup building next-gen SaaS products.',
                    location='Mumbai, Maharashtra', is_verified=True)
    db.session.add(emp2)

    db.session.flush()

    # Jobs
    jobs_data = [
        dict(employer_id=emp1.id, title='Senior Python Developer',
             description='We are looking for an experienced Python developer to join our backend team. You will design and build scalable APIs, work with databases, and collaborate with cross-functional teams.',
             requirements='5+ years Python, Flask/Django, PostgreSQL, REST APIs, Git',
             location='Hyderabad', job_type='Full-time', category='Software Development',
             salary_min=80000, salary_max=120000, experience='5+ years',
             deadline=datetime.utcnow()+timedelta(days=30)),
        dict(employer_id=emp1.id, title='React Frontend Engineer',
             description='Join our frontend team to build beautiful, responsive web applications. You will work closely with designers and backend engineers.',
             requirements='3+ years React.js, TypeScript, CSS3, REST API integration',
             location='Remote', job_type='Remote', category='Frontend Development',
             salary_min=60000, salary_max=90000, experience='3+ years',
             deadline=datetime.utcnow()+timedelta(days=25)),
        dict(employer_id=emp1.id, title='DevOps Engineer',
             description='Manage CI/CD pipelines, cloud infrastructure, and deployment automation for our growing platform.',
             requirements='AWS, Docker, Kubernetes, Jenkins, Linux, Bash scripting',
             location='Hyderabad', job_type='Full-time', category='DevOps / Cloud',
             salary_min=70000, salary_max=110000, experience='3-5 years',
             deadline=datetime.utcnow()+timedelta(days=20)),
        dict(employer_id=emp2.id, title='Data Analyst',
             description='Analyze business data, create dashboards, and deliver actionable insights to stakeholders across the organization.',
             requirements='Python, SQL, Tableau/PowerBI, statistics, Excel',
             location='Mumbai', job_type='Full-time', category='Data & Analytics',
             salary_min=50000, salary_max=75000, experience='1-3 years',
             deadline=datetime.utcnow()+timedelta(days=15)),
        dict(employer_id=emp2.id, title='UI/UX Designer',
             description='Design intuitive and visually stunning user interfaces for our web and mobile products.',
             requirements='Figma, Adobe XD, prototyping, user research, CSS basics',
             location='Mumbai', job_type='Full-time', category='Design',
             salary_min=45000, salary_max=70000, experience='2+ years',
             deadline=datetime.utcnow()+timedelta(days=18)),
        dict(employer_id=emp2.id, title='Python Intern',
             description='6-month internship program for students and fresh graduates to work on real-world Python projects.',
             requirements='Basic Python, willingness to learn, strong fundamentals',
             location='Mumbai', job_type='Internship', category='Software Development',
             salary_min=15000, salary_max=25000, experience='Fresher',
             deadline=datetime.utcnow()+timedelta(days=10)),
    ]
    for jd in jobs_data:
        db.session.add(Job(**jd))

    db.session.flush()

    # Welcome notifications
    for u in [s1, s2]:
        db.session.add(Notification(
            user_id=u.id,
            title='Welcome to Online Job Portal!',
            message='Your account has been created. Complete your profile and start applying for jobs.',
            type='success'
        ))

    db.session.commit()
    print('[SEED] Demo data inserted successfully.')
