from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, User, Employer, Job, Application, ActivityLog, Notification
from sqlalchemy import func

admin_bp = Blueprint('admin', __name__)

def admin_only(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Access denied. Admins only.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated

# ── DASHBOARD ─────────────────────────────────────────────────────────────────
@admin_bp.route('/dashboard')
@login_required
@admin_only
def dashboard():
    stats = {
        'total_users':     User.query.count(),
        'total_seekers':   User.query.filter_by(role='seeker').count(),
        'total_employers': Employer.query.count(),
        'verified_emp':    Employer.query.filter_by(is_verified=True).count(),
        'pending_emp':     Employer.query.filter_by(is_verified=False).count(),
        'total_jobs':      Job.query.count(),
        'active_jobs':     Job.query.filter_by(is_active=True).count(),
        'total_apps':      Application.query.count(),
        'hired':           Application.query.filter_by(status='hired').count(),
    }
    recent_users   = User.query.order_by(User.created_at.desc()).limit(6).all()
    pending_emps   = Employer.query.filter_by(is_verified=False).all()
    recent_logs    = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(10).all()
    return render_template('admin/dashboard.html', stats=stats,
                           recent_users=recent_users, pending_emps=pending_emps,
                           recent_logs=recent_logs)

# ── USERS ─────────────────────────────────────────────────────────────────────
@admin_bp.route('/users')
@login_required
@admin_only
def users():
    role   = request.args.get('role', '')
    search = request.args.get('q', '').strip()
    query  = User.query
    if role:
        query = query.filter_by(role=role)
    if search:
        query = query.filter(User.name.ilike(f'%{search}%') |
                             User.email.ilike(f'%{search}%'))
    all_users = query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=all_users, role=role, q=search)

# ── TOGGLE USER ACTIVE ────────────────────────────────────────────────────────
@admin_bp.route('/users/<int:uid>/toggle')
@login_required
@admin_only
def toggle_user(uid):
    user = User.query.get_or_404(uid)
    if user.role == 'admin':
        flash('Cannot deactivate admin accounts.', 'warning')
        return redirect(url_for('admin.users'))
    user.is_active = not user.is_active
    db.session.commit()
    flash(f'User {"activated" if user.is_active else "deactivated"}.', 'success')
    return redirect(url_for('admin.users'))

# ── EMPLOYERS ─────────────────────────────────────────────────────────────────
@admin_bp.route('/employers')
@login_required
@admin_only
def employers():
    all_emps = Employer.query.order_by(Employer.created_at.desc()).all()
    return render_template('admin/employers.html', employers=all_emps)

# ── VERIFY EMPLOYER ───────────────────────────────────────────────────────────
@admin_bp.route('/employers/<int:eid>/verify')
@login_required
@admin_only
def verify_employer(eid):
    emp = Employer.query.get_or_404(eid)
    emp.is_verified = True
    db.session.add(Notification(user_id=emp.user_id,
        title='Company Verified ✅',
        message=f'Your company "{emp.company_name}" has been verified. You can now post jobs!',
        type='success'))
    db.session.commit()
    flash(f'{emp.company_name} verified successfully!', 'success')
    return redirect(url_for('admin.employers'))

# ── REJECT EMPLOYER ───────────────────────────────────────────────────────────
@admin_bp.route('/employers/<int:eid>/reject')
@login_required
@admin_only
def reject_employer(eid):
    emp = Employer.query.get_or_404(eid)
    emp.is_verified = False
    db.session.add(Notification(user_id=emp.user_id,
        title='Company Verification Update',
        message=f'Your company "{emp.company_name}" verification was not approved. Please update your profile and contact admin.',
        type='warning'))
    db.session.commit()
    flash(f'{emp.company_name} verification rejected.', 'warning')
    return redirect(url_for('admin.employers'))

# ── JOBS ──────────────────────────────────────────────────────────────────────
@admin_bp.route('/jobs')
@login_required
@admin_only
def jobs():
    category = request.args.get('category', '').strip()
    job_type = request.args.get('type', '').strip()
    status   = request.args.get('status', '').strip()
    search   = request.args.get('q', '').strip()
    
    query = Job.query
    if category:
        query = query.filter(Job.category.ilike(f'%{category}%'))
    if job_type:
        query = query.filter(Job.job_type == job_type)
    if status == 'active':
        query = query.filter_by(is_active=True)
    elif status == 'inactive':
        query = query.filter_by(is_active=False)
    if search:
        from models import Employer
        query = query.join(Employer).filter(
            Job.title.ilike(f'%{search}%') |
            Employer.company_name.ilike(f'%{search}%')
        )
        
    all_jobs = query.order_by(Job.created_at.desc()).all()
    
    categories = ['Software Development', 'Frontend Development', 'Data & Analytics',
                  'DevOps / Cloud', 'Design', 'Marketing', 'Finance', 'HR']
    job_types  = ['Full-time', 'Part-time', 'Remote', 'Internship', 'Contract']
    
    return render_template('admin/jobs.html', jobs=all_jobs, 
                           categories=categories, job_types=job_types,
                           category=category, type=job_type, status=status, q=search)

# ── TOGGLE JOB ────────────────────────────────────────────────────────────────
@admin_bp.route('/jobs/<int:job_id>/toggle')
@login_required
@admin_only
def toggle_job(job_id):
    job = Job.query.get_or_404(job_id)
    job.is_active = not job.is_active
    db.session.commit()
    flash(f'Job {"activated" if job.is_active else "deactivated"}.', 'success')
    return redirect(url_for('admin.jobs'))

# ── ANALYTICS ─────────────────────────────────────────────────────────────────
@admin_bp.route('/analytics')
@login_required
@admin_only
def analytics():
    category_stats = db.session.query(Job.category, func.count(Job.id))\
                               .group_by(Job.category).all()
    type_stats     = db.session.query(Job.job_type, func.count(Job.id))\
                               .group_by(Job.job_type).all()
    status_stats   = db.session.query(Application.status, func.count(Application.id))\
                               .group_by(Application.status).all()
    return render_template('admin/analytics.html',
                           category_stats=category_stats,
                           type_stats=type_stats,
                           status_stats=status_stats)
