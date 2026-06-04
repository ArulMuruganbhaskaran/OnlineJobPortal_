import os, uuid
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from models import db, User, Application, Job, Resume, Notification, ActivityLog
from datetime import datetime

seeker_bp = Blueprint('seeker', __name__)

def seeker_only(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'seeker':
            flash('Access denied.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated

def log_activity(action, details=''):
    db.session.add(ActivityLog(user_id=current_user.id, action=action,
                               details=details, ip_address=request.remote_addr))

# ── DASHBOARD ─────────────────────────────────────────────────────────────────
@seeker_bp.route('/dashboard')
@login_required
@seeker_only
def dashboard():
    apps = Application.query.filter_by(user_id=current_user.id)\
                            .order_by(Application.applied_at.desc()).all()
    notifs = Notification.query.filter_by(user_id=current_user.id, is_read=False)\
                               .order_by(Notification.created_at.desc()).limit(5).all()
    recent_jobs = Job.query.filter_by(is_active=True).order_by(Job.created_at.desc()).limit(4).all()
    stats = {
        'total':      len(apps),
        'pending':    sum(1 for a in apps if a.status == 'pending'),
        'shortlisted':sum(1 for a in apps if a.status == 'shortlisted'),
        'hired':      sum(1 for a in apps if a.status == 'hired'),
    }
    return render_template('seeker/dashboard.html', apps=apps, notifs=notifs,
                           recent_jobs=recent_jobs, stats=stats)

# ── PROFILE ───────────────────────────────────────────────────────────────────
@seeker_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@seeker_only
def profile():
    if request.method == 'POST':
        current_user.name             = request.form.get('name', current_user.name).strip()
        current_user.phone            = request.form.get('phone', '').strip()
        current_user.location         = request.form.get('location', '').strip()
        current_user.bio              = request.form.get('bio', '').strip()
        current_user.skills           = request.form.get('skills', '').strip()
        current_user.linkedin         = request.form.get('linkedin', '').strip()
        current_user.experience_years = request.form.get('experience_years', '').strip()
        current_user.education        = request.form.get('education', '').strip()
        current_user.work_experience  = request.form.get('work_experience', '').strip()
        db.session.commit()
        log_activity('PROFILE_UPDATE', 'Seeker updated profile')
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('seeker.profile'))
    return render_template('seeker/profile.html')

# ── RESUME UPLOAD ─────────────────────────────────────────────────────────────
@seeker_bp.route('/resume', methods=['GET', 'POST'])
@login_required
@seeker_only
def resume():
    existing = Resume.query.filter_by(user_id=current_user.id).first()
    if request.method == 'POST':
        file = request.files.get('resume')
        if not file or file.filename == '':
            flash('Please select a file.', 'danger')
            return redirect(url_for('seeker.resume'))
        ext = file.filename.rsplit('.', 1)[-1].lower()
        if ext not in current_app.config['ALLOWED_EXTENSIONS']:
            flash('Only PDF, DOC, DOCX files allowed.', 'danger')
            return redirect(url_for('seeker.resume'))
        filename = f"{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        if existing:
            # remove old file
            old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], existing.filename)
            if os.path.exists(old_path):
                os.remove(old_path)
            existing.filename      = filename
            existing.original_name = file.filename
            existing.uploaded_at   = datetime.utcnow()
        else:
            existing = Resume(user_id=current_user.id, filename=filename,
                              original_name=file.filename)
            db.session.add(existing)
        db.session.add(Notification(user_id=current_user.id, title='Resume Uploaded',
            message=f'Your resume "{file.filename}" has been uploaded successfully.',
            type='success'))
        log_activity('RESUME_UPLOAD', f'Uploaded {file.filename}')
        db.session.commit()
        flash('Resume uploaded successfully!', 'success')
        return redirect(url_for('seeker.resume'))
    return render_template('seeker/resume.html', existing=existing)

# ── APPLY FOR JOB ─────────────────────────────────────────────────────────────
@seeker_bp.route('/apply/<int:job_id>', methods=['GET', 'POST'])
@login_required
@seeker_only
def apply(job_id):
    job = Job.query.get_or_404(job_id)
    if not job.is_active:
        flash('This job is no longer active.', 'warning')
        return redirect(url_for('main.job_detail', job_id=job_id))
    existing = Application.query.filter_by(job_id=job_id, user_id=current_user.id).first()
    if existing:
        flash('You have already applied for this job.', 'info')
        return redirect(url_for('seeker.dashboard'))
    if request.method == 'POST':
        cover = request.form.get('cover_letter', '').strip()
        app_obj = Application(job_id=job_id, user_id=current_user.id, cover_letter=cover)
        db.session.add(app_obj)
        db.session.add(Notification(user_id=current_user.id,
            title='Application Submitted',
            message=f'Your application for "{job.title}" at {job.employer.company_name} has been submitted.',
            type='success'))
        log_activity('APPLY', f'Applied to job {job_id}: {job.title}')
        db.session.commit()
        flash('Application submitted successfully!', 'success')
        return redirect(url_for('seeker.dashboard'))
    return render_template('seeker/apply.html', job=job)

# ── APPLICATIONS LIST ─────────────────────────────────────────────────────────
@seeker_bp.route('/applications')
@login_required
@seeker_only
def applications():
    apps = Application.query.filter_by(user_id=current_user.id)\
                            .order_by(Application.applied_at.desc()).all()
    return render_template('seeker/applications.html', apps=apps)

# ── NOTIFICATIONS ─────────────────────────────────────────────────────────────
@seeker_bp.route('/notifications')
@login_required
def notifications():
    notifs = Notification.query.filter_by(user_id=current_user.id)\
                               .order_by(Notification.created_at.desc()).all()
    for n in notifs:
        n.is_read = True
    db.session.commit()
    return render_template('seeker/notifications.html', notifs=notifs)

# ── DELETE NOTIFICATION ────────────────────────────────────────────────────────
@seeker_bp.route('/notifications/<int:nid>/delete', methods=['POST'])
@login_required
def delete_notification(nid):
    n = Notification.query.get_or_404(nid)
    if n.user_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('seeker.notifications'))
    db.session.delete(n)
    db.session.commit()
    flash('Notification deleted.', 'success')
    return redirect(url_for('seeker.notifications'))

# ── CLEAR ALL NOTIFICATIONS ───────────────────────────────────────────────────
@seeker_bp.route('/notifications/clear', methods=['POST'])
@login_required
def clear_notifications():
    Notification.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    flash('All notifications cleared.', 'success')
    return redirect(url_for('seeker.notifications'))

# ── DOWNLOAD RESUME ───────────────────────────────────────────────────────────
@seeker_bp.route('/resume/download')
@login_required
def download_resume():
    from flask import send_from_directory, abort
    user_id = request.args.get('user_id', type=int)
    
    if user_id is not None and user_id != current_user.id:
        if current_user.role == 'employer':
            from models import Employer, Job, Application
            emp = Employer.query.filter_by(user_id=current_user.id).first()
            if not emp:
                abort(403)
            app_exists = Application.query.join(Job).filter(
                Application.user_id == user_id,
                Job.employer_id == emp.id
            ).first()
            if not app_exists:
                abort(403)
        elif current_user.role == 'admin':
            pass
        else:
            abort(403)
    else:
        user_id = current_user.id

    resume = Resume.query.filter_by(user_id=user_id).first()
    if not resume:
        flash('No resume uploaded yet.', 'warning')
        if current_user.role == 'seeker':
            return redirect(url_for('seeker.resume'))
        return redirect(request.referrer or url_for('main.index'))
    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(upload_folder, resume.filename,
                               as_attachment=True,
                               download_name=resume.original_name)

# ── WITHDRAW APPLICATION ──────────────────────────────────────────────────────
@seeker_bp.route('/applications/<int:app_id>/withdraw', methods=['POST'])
@login_required
@seeker_only
def withdraw_application(app_id):
    app_obj = Application.query.get_or_404(app_id)
    if app_obj.user_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('seeker.applications'))
    
    # Only allow withdrawal if status is pending or reviewed
    if app_obj.status not in ['pending', 'reviewed']:
        flash('Cannot withdraw application at this stage.', 'warning')
        return redirect(url_for('seeker.applications'))
        
    db.session.delete(app_obj)
    log_activity('WITHDRAW_APPLICATION', f'Withdrew application for job {app_obj.job_id}: {app_obj.job.title}')
    db.session.commit()
    flash('Application withdrawn successfully.', 'success')
    return redirect(url_for('seeker.applications'))
