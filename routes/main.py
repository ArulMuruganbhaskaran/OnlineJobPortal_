from flask import Blueprint, render_template, request
from flask_login import current_user
from models import Job, Employer
from sqlalchemy import or_

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    featured_jobs = Job.query.filter_by(is_active=True).order_by(Job.created_at.desc()).limit(6).all()
    total_jobs     = Job.query.filter_by(is_active=True).count()
    total_employers= Employer.query.filter_by(is_verified=True).count()
    return render_template('main/index.html',
                           featured_jobs=featured_jobs,
                           total_jobs=total_jobs,
                           total_employers=total_employers)

@main_bp.route('/jobs')
def jobs():
    q        = request.args.get('q', '').strip()
    location = request.args.get('location', '').strip()
    job_type = request.args.get('type', '').strip()
    category = request.args.get('category', '').strip()
    page     = request.args.get('page', 1, type=int)

    query = Job.query.filter_by(is_active=True)
    if q:
        query = query.filter(or_(Job.title.ilike(f'%{q}%'),
                                 Job.description.ilike(f'%{q}%'),
                                 Job.requirements.ilike(f'%{q}%')))
    if location:
        query = query.filter(Job.location.ilike(f'%{location}%'))
    if job_type:
        query = query.filter(Job.job_type == job_type)
    if category:
        query = query.filter(Job.category.ilike(f'%{category}%'))

    pagination = query.order_by(Job.created_at.desc()).paginate(page=page, per_page=9, error_out=False)
    categories = ['Software Development', 'Frontend Development', 'Data & Analytics',
                  'DevOps / Cloud', 'Design', 'Marketing', 'Finance', 'HR']
    job_types  = ['Full-time', 'Part-time', 'Remote', 'Internship', 'Contract']
    return render_template('main/jobs.html', pagination=pagination,
                           q=q, location=location, job_type=job_type,
                           category=category, categories=categories, job_types=job_types)

@main_bp.route('/jobs/<int:job_id>')
def job_detail(job_id):
    job = Job.query.get_or_404(job_id)
    job.views += 1
    from models import db
    db.session.commit()
    already_applied = False
    if current_user.is_authenticated and current_user.role == 'seeker':
        from models import Application
        already_applied = Application.query.filter_by(
            job_id=job_id, user_id=current_user.id).first() is not None
    return render_template('main/job_detail.html', job=job, already_applied=already_applied)

@main_bp.route('/about')
def about():
    from models import User, Application
    total_jobs      = Job.query.filter_by(is_active=True).count()
    total_employers = Employer.query.filter_by(is_verified=True).count()
    total_seekers   = User.query.filter_by(role='seeker').count()
    total_apps      = Application.query.count()
    return render_template('main/about.html',
                           total_jobs=total_jobs,
                           total_employers=total_employers,
                           total_seekers=total_seekers,
                           total_apps=total_apps)
