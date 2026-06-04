from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, Employer, ActivityLog, Notification
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

def log_activity(user_id, action, details=''):
    db.session.add(ActivityLog(user_id=user_id, action=action, details=details,
                               ip_address=request.remote_addr))
    db.session.commit()

# ── REGISTER ─────────────────────────────────────────────────────────────────
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        name     = request.form.get('name', '').strip()
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')
        role     = request.form.get('role', 'seeker')

        if not all([name, email, password, confirm]):
            flash('All fields are required.', 'danger')
            return render_template('auth/register.html')
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please log in.', 'warning')
            return redirect(url_for('auth.login'))

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        if role == 'employer':
            company_name = request.form.get('company_name', '').strip()
            emp = Employer(user_id=user.id,
                           company_name=company_name or f"{name}'s Company")
            db.session.add(emp)

        db.session.add(Notification(user_id=user.id,
            title='Welcome to Online Job Portal!',
            message='Your account has been created successfully. Complete your profile to get started.',
            type='success'))
        db.session.commit()
        log_activity(user.id, 'REGISTER', f'New {role} registered')
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')

# ── LOGIN ─────────────────────────────────────────────────────────────────────
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return _redirect_dashboard(current_user.role)
    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            if not user.is_active:
                flash('Your account has been deactivated. Contact admin.', 'danger')
                return render_template('auth/login.html')
            login_user(user, remember=remember)
            log_activity(user.id, 'LOGIN', 'Successful login')
            flash(f'Welcome back, {user.name}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or _url_dashboard(user.role))
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html')

# ── LOGOUT ────────────────────────────────────────────────────────────────────
@auth_bp.route('/logout')
@login_required
def logout():
    log_activity(current_user.id, 'LOGOUT', 'User logged out')
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('main.index'))

# ── HELPERS ──────────────────────────────────────────────────────────────────
def _url_dashboard(role):
    if role == 'employer': return url_for('employer.dashboard')
    if role == 'admin':    return url_for('admin.dashboard')
    return url_for('seeker.dashboard')

def _redirect_dashboard(role):
    return redirect(_url_dashboard(role))
