from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, Job, Employer, Application, Notification, ActivityLog
from datetime import datetime

employer_bp = Blueprint('employer', __name__)

def employer_only(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'employer':
            flash('Access denied.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated

def log(action, details=''):
    db.session.add(ActivityLog(user_id=current_user.id, action=action,
                               details=details, ip_address=request.remote_addr))

# ── DASHBOARD ─────────────────────────────────────────────────────────────────
@employer_bp.route('/dashboard')
@login_required
@employer_only
def dashboard():
    emp = Employer.query.filter_by(user_id=current_user.id).first()
    if not emp:
        flash('Please complete your company profile first.', 'warning')
        return redirect(url_for('employer.company_profile'))
    jobs = Job.query.filter_by(employer_id=emp.id).order_by(Job.created_at.desc()).all()
    total_apps   = sum(len(j.applications) for j in jobs)
    pending_apps = sum(1 for j in jobs for a in j.applications if a.status == 'pending')
    shortlisted  = sum(1 for j in jobs for a in j.applications if a.status == 'shortlisted')
    active_jobs  = sum(1 for j in jobs if j.is_active)
    recent_apps  = Application.query.join(Job).filter(Job.employer_id == emp.id)\
                              .order_by(Application.applied_at.desc()).limit(8).all()
    return render_template('employer/dashboard.html', emp=emp, jobs=jobs,
                           total_apps=total_apps, pending_apps=pending_apps,
                           shortlisted=shortlisted, active_jobs=active_jobs,
                           recent_apps=recent_apps)

# ── COMPANY PROFILE ───────────────────────────────────────────────────────────
@employer_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@employer_only
def company_profile():
    emp = Employer.query.filter_by(user_id=current_user.id).first()
    if request.method == 'POST':
        if not emp:
            emp = Employer(user_id=current_user.id)
            db.session.add(emp)
        emp.company_name  = request.form.get('company_name', '').strip()
        emp.company_email = request.form.get('company_email', '').strip()
        emp.website       = request.form.get('website', '').strip()
        emp.industry      = request.form.get('industry', '').strip()
        emp.company_size  = request.form.get('company_size', '').strip()
        emp.description   = request.form.get('description', '').strip()
        emp.location      = request.form.get('location', '').strip()
        current_user.phone = request.form.get('phone', '').strip()
        log('COMPANY_PROFILE_UPDATE', f'Updated profile for {emp.company_name}')
        db.session.commit()
        flash('Company profile updated!', 'success')
        return redirect(url_for('employer.dashboard'))
    return render_template('employer/company_profile.html', emp=emp)

# ── POST JOB ──────────────────────────────────────────────────────────────────
@employer_bp.route('/post-job', methods=['GET', 'POST'])
@login_required
@employer_only
def post_job():
    emp = Employer.query.filter_by(user_id=current_user.id).first()
    if not emp:
        flash('Complete your company profile first.', 'warning')
        return redirect(url_for('employer.company_profile'))
    if not emp.is_verified:
        flash('Your company must be verified by admin before posting jobs.', 'warning')
        return redirect(url_for('employer.dashboard'))

    if request.method == 'POST':
        deadline_str = request.form.get('deadline', '')
        deadline = datetime.strptime(deadline_str, '%Y-%m-%d') if deadline_str else None
        job = Job(
            employer_id  = emp.id,
            title        = request.form.get('title', '').strip(),
            description  = request.form.get('description', '').strip(),
            requirements = request.form.get('requirements', '').strip(),
            location     = request.form.get('location', '').strip(),
            job_type     = request.form.get('job_type', '').strip(),
            category     = request.form.get('category', '').strip(),
            salary_min   = int(request.form.get('salary_min') or 0),
            salary_max   = int(request.form.get('salary_max') or 0),
            experience   = request.form.get('experience', '').strip(),
            deadline     = deadline,
        )
        db.session.add(job)
        log('POST_JOB', f'Posted job: {job.title}')
        db.session.commit()
        flash('Job posted successfully!', 'success')
        return redirect(url_for('employer.dashboard'))
    categories = ['Software Development', 'Frontend Development', 'Data & Analytics',
                  'DevOps / Cloud', 'Design', 'Marketing', 'Finance', 'HR']
    job_types  = ['Full-time', 'Part-time', 'Remote', 'Internship', 'Contract']
    return render_template('employer/post_job.html', categories=categories, job_types=job_types)

# ── EDIT JOB ──────────────────────────────────────────────────────────────────
@employer_bp.route('/jobs/<int:job_id>/edit', methods=['GET', 'POST'])
@login_required
@employer_only
def edit_job(job_id):
    emp = Employer.query.filter_by(user_id=current_user.id).first_or_404()
    job = Job.query.filter_by(id=job_id, employer_id=emp.id).first_or_404()
    if request.method == 'POST':
        job.title        = request.form.get('title', '').strip()
        job.description  = request.form.get('description', '').strip()
        job.requirements = request.form.get('requirements', '').strip()
        job.location     = request.form.get('location', '').strip()
        job.job_type     = request.form.get('job_type', '').strip()
        job.category     = request.form.get('category', '').strip()
        job.salary_min   = int(request.form.get('salary_min') or 0)
        job.salary_max   = int(request.form.get('salary_max') or 0)
        job.experience   = request.form.get('experience', '').strip()
        deadline_str = request.form.get('deadline', '')
        job.deadline = datetime.strptime(deadline_str, '%Y-%m-%d') if deadline_str else None
        log('EDIT_JOB', f'Edited job {job_id}: {job.title}')
        db.session.commit()
        flash('Job updated!', 'success')
        return redirect(url_for('employer.dashboard'))
    categories = ['Software Development', 'Frontend Development', 'Data & Analytics',
                  'DevOps / Cloud', 'Design', 'Marketing', 'Finance', 'HR']
    job_types  = ['Full-time', 'Part-time', 'Remote', 'Internship', 'Contract']
    return render_template('employer/post_job.html', job=job,
                           categories=categories, job_types=job_types, edit=True)

# ── TOGGLE JOB ────────────────────────────────────────────────────────────────
@employer_bp.route('/jobs/<int:job_id>/toggle')
@login_required
@employer_only
def toggle_job(job_id):
    emp = Employer.query.filter_by(user_id=current_user.id).first_or_404()
    job = Job.query.filter_by(id=job_id, employer_id=emp.id).first_or_404()
    job.is_active = not job.is_active
    log('TOGGLE_JOB', f'Job {job_id} active={job.is_active}')
    db.session.commit()
    flash(f'Job {"activated" if job.is_active else "deactivated"}.', 'success')
    return redirect(url_for('employer.dashboard'))

# ── VIEW APPLICANTS ───────────────────────────────────────────────────────────
@employer_bp.route('/jobs/<int:job_id>/applicants')
@login_required
@employer_only
def applicants(job_id):
    emp = Employer.query.filter_by(user_id=current_user.id).first_or_404()
    job = Job.query.filter_by(id=job_id, employer_id=emp.id).first_or_404()
    apps = Application.query.filter_by(job_id=job_id)\
                            .order_by(Application.applied_at.desc()).all()
    return render_template('employer/applicants.html', job=job, apps=apps)

# ── UPDATE APP STATUS ─────────────────────────────────────────────────────────
@employer_bp.route('/applications/<int:app_id>/status', methods=['POST'])
@login_required
@employer_only
def update_status(app_id):
    app_obj = Application.query.get_or_404(app_id)
    emp = Employer.query.filter_by(user_id=current_user.id).first_or_404()
    if app_obj.job.employer_id != emp.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('employer.dashboard'))
    new_status = request.form.get('status', 'pending')
    app_obj.status = new_status
    app_obj.notes  = request.form.get('notes', '').strip()
    status_map = {
        'reviewed':    ('Application Reviewed', 'Your application has been reviewed by the employer.', 'info'),
        'shortlisted': ('🎉 You\'ve been Shortlisted!', f'Congratulations! You have been shortlisted for "{app_obj.job.title}".', 'success'),
        'rejected':    ('Application Update', f'Thank you for applying to "{app_obj.job.title}". We\'ve decided to move forward with other candidates.', 'warning'),
        'hired':       ('🎊 Job Offer!', f'Congratulations! You have been selected for "{app_obj.job.title}" at {emp.company_name}!', 'success'),
    }
    if new_status in status_map:
        title, msg, ntype = status_map[new_status]
        db.session.add(Notification(user_id=app_obj.user_id,
                                    title=title, message=msg, type=ntype))
    log('UPDATE_APP_STATUS', f'App {app_id} → {new_status}')
    db.session.commit()
    flash(f'Application status updated to {new_status}.', 'success')
    return redirect(url_for('employer.applicants', job_id=app_obj.job_id))
