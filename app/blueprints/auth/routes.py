from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db
from app.models.user import User, ROLES
from app.models.organization import Organization
from app.services.auth_guard import log_audit

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = True if request.form.get('remember') else False

        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(password):
            flash('Invalid email or password', 'error')
            return render_template('auth/login.html')

        if not user.is_active:
            flash('Your account has been deactivated. Please contact an administrator.', 'error')
            return render_template('auth/login.html')

        login_user(user, remember=remember)
        log_audit('login', 'User', user.id, description=f"User {user.email} logged in successfully")
        
        next_page = request.args.get('next')
        if not next_page or not next_page.startswith('/'):
            next_page = url_for('dashboard.index')
        return redirect(next_page)

    return render_template('auth/login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip() or None
        password = request.form.get('password', '')
        role = request.form.get('role', 'sales_executive')
        org_name = request.form.get('org_name', 'Apex Real Estate').strip()

        if not first_name or not last_name or not email or not password:
            flash('All required fields (Name, Email, Password) must be provided.', 'error')
            return render_template('auth/register.html')

        if User.query.filter_by(email=email).first():
            flash('An account with this email address already exists.', 'error')
            return render_template('auth/register.html')

        if role not in ROLES:
            role = 'sales_executive'

        # Fetch or create organization
        org = Organization.query.filter_by(name=org_name).first()
        if not org:
            slug = org_name.lower().replace(' ', '-')
            org = Organization(name=org_name, slug=slug)
            db.session.add(org)
            db.session.commit()

        new_user = User(
            organization_id=org.id,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            role=role,
            is_active=True
        )
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)
        log_audit('register', 'User', new_user.id, description=f"New user registered: {new_user.email}")
        flash(f'Account created successfully! Welcome to Apex CRM, {new_user.first_name}.', 'success')
        return redirect(url_for('dashboard.index'))

    return render_template('auth/register.html', roles=ROLES)

@auth_bp.route('/quick-login/<role_name>', methods=['GET'])
def quick_login(role_name):
    """
    Convenience route for reviewers & enterprise demos to switch personas instantly.
    """
    user = User.query.filter_by(role=role_name, is_active=True).first()
    if not user:
        from app.services.seeder import seed_if_empty
        seed_if_empty()
        user = User.query.filter_by(role=role_name, is_active=True).first()
    if not user:
        user = User.query.first()
    if user:
        login_user(user)
        flash(f"Switched persona to {user.full_name} ({user.role_title})", "info")
    return redirect(url_for('dashboard.index'))

@auth_bp.route('/logout', methods=['POST', 'GET'])
@login_required
def logout():
    log_audit('logout', 'User', current_user.id, description=f"User {current_user.email} logged out")
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))
