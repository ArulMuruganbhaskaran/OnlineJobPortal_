from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# ─── USER ────────────────────────────────────────────────────────────────────
class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(120), nullable=False)
    email         = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20), nullable=False, default='seeker')  # seeker | employer | admin
    phone            = db.Column(db.String(20))
    location         = db.Column(db.String(120))
    bio              = db.Column(db.Text)
    skills           = db.Column(db.Text)          # comma-separated
    linkedin         = db.Column(db.String(200))
    experience_years = db.Column(db.String(50))
    education        = db.Column(db.String(100))
    work_experience  = db.Column(db.Text)
    is_active        = db.Column(db.Boolean, default=True)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow)


    # relationships
    applications  = db.relationship('Application', backref='applicant', lazy=True, foreign_keys='Application.user_id')
    resume        = db.relationship('Resume', backref='owner', uselist=False, lazy=True)
    notifications = db.relationship('Notification', backref='recipient', lazy=True)
    activity_logs = db.relationship('ActivityLog', backref='user', lazy=True)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    def __repr__(self):
        return f'<User {self.email} [{self.role}]>'


# ─── EMPLOYER ────────────────────────────────────────────────────────────────
class Employer(db.Model):
    __tablename__ = 'employers'
    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    company_name  = db.Column(db.String(150), nullable=False)
    company_email = db.Column(db.String(150))
    website       = db.Column(db.String(200))
    industry      = db.Column(db.String(100))
    company_size  = db.Column(db.String(50))
    description   = db.Column(db.Text)
    location      = db.Column(db.String(150))
    logo          = db.Column(db.String(200))
    is_verified   = db.Column(db.Boolean, default=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    user          = db.relationship('User', backref='employer_profile', uselist=False)
    jobs          = db.relationship('Job', backref='employer', lazy=True)

    def __repr__(self):
        return f'<Employer {self.company_name}>'


# ─── JOB ─────────────────────────────────────────────────────────────────────
class Job(db.Model):
    __tablename__ = 'jobs'
    id            = db.Column(db.Integer, primary_key=True)
    employer_id   = db.Column(db.Integer, db.ForeignKey('employers.id'), nullable=False)
    title         = db.Column(db.String(200), nullable=False)
    description   = db.Column(db.Text, nullable=False)
    requirements  = db.Column(db.Text)
    location      = db.Column(db.String(150))
    job_type      = db.Column(db.String(50))       # Full-time, Part-time, Remote, Internship
    category      = db.Column(db.String(100))
    salary_min    = db.Column(db.Integer)
    salary_max    = db.Column(db.Integer)
    experience    = db.Column(db.String(50))
    deadline      = db.Column(db.DateTime)
    is_active     = db.Column(db.Boolean, default=True)
    views         = db.Column(db.Integer, default=0)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    applications  = db.relationship('Application', backref='job', lazy=True)

    def __repr__(self):
        return f'<Job {self.title}>'


# ─── APPLICATION ─────────────────────────────────────────────────────────────
class Application(db.Model):
    __tablename__ = 'applications'
    id            = db.Column(db.Integer, primary_key=True)
    job_id        = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    cover_letter  = db.Column(db.Text)
    status        = db.Column(db.String(30), default='pending')  # pending|reviewed|shortlisted|rejected|hired
    applied_at    = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at    = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    notes         = db.Column(db.Text)    # employer notes

    def __repr__(self):
        return f'<Application job={self.job_id} user={self.user_id} [{self.status}]>'


# ─── RESUME ──────────────────────────────────────────────────────────────────
class Resume(db.Model):
    __tablename__ = 'resumes'
    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    filename      = db.Column(db.String(200))
    original_name = db.Column(db.String(200))
    uploaded_at   = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Resume user={self.user_id}>'


# ─── NOTIFICATION ────────────────────────────────────────────────────────────
class Notification(db.Model):
    __tablename__ = 'notifications'
    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title         = db.Column(db.String(200), nullable=False)
    message       = db.Column(db.Text, nullable=False)
    type          = db.Column(db.String(50), default='info')   # info|success|warning|danger
    is_read       = db.Column(db.Boolean, default=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Notification user={self.user_id} read={self.is_read}>'


# ─── ACTIVITY LOG ────────────────────────────────────────────────────────────
class ActivityLog(db.Model):
    __tablename__ = 'activity_logs'
    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'))
    action        = db.Column(db.String(200), nullable=False)
    details       = db.Column(db.Text)
    ip_address    = db.Column(db.String(50))
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<ActivityLog {self.action}>'
