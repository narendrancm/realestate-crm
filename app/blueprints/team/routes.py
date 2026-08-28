from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models import User, AuditLog, ROLES
from app.services.auth_guard import get_tenant_query, log_audit, roles_required

team_bp = Blueprint('team', __name__)

@team_bp.route('/', methods=['GET'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager')
def list_team():
    users = get_tenant_query(User).order_by(User.created_at.desc()).all()
    return render_template('team/list.html', users=users, roles=ROLES)

@team_bp.route('/new', methods=['POST'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager')
def add_member():
    first_name = request.form.get('first_name', '').strip()
    last_name = request.form.get('last_name', '').strip()
    email = request.form.get('email', '').strip().lower()
    phone = request.form.get('phone', '').strip() or None
    role = request.form.get('role', 'sales_executive')
    target = request.form.get('monthly_target', type=float) or 10000000.00
    password = request.form.get('password', 'ApexSales123!')

    if not first_name or not last_name or not email:
        flash('First name, Last name, and Email are required.', 'error')
        return redirect(url_for('team.list_team'))

    if User.query.filter_by(email=email).first():
        flash('A user with this email already exists.', 'error')
        return redirect(url_for('team.list_team'))

    user = User(
        organization_id=current_user.organization_id,
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        role=role,
        monthly_target=target,
        is_active=True
    )
    user.set_password(password)

    db.session.add(user)
    db.session.commit()
    log_audit('create_user', 'User', user.id, new_values={'email': email, 'role': role, 'name': user.full_name})
    flash(f"Team member {user.full_name} ({user.role_title}) added successfully.", "success")
    return redirect(url_for('team.list_team'))

@team_bp.route('/<int:id>/role', methods=['POST'])
@login_required
@roles_required('super_admin', 'admin')
def update_role(id):
    user = get_tenant_query(User).filter_by(id=id).first_or_404()
    new_role = request.form.get('role')
    target = request.form.get('monthly_target', type=float)
    is_active = True if request.form.get('is_active') else False

    if new_role in ROLES:
        old_role = user.role
        user.role = new_role
        if target is not None:
            user.monthly_target = target
        user.is_active = is_active
        db.session.commit()
        log_audit('update_role', 'User', user.id, old_values={'role': old_role}, new_values={'role': new_role, 'active': is_active})
        flash(f"Updated {user.full_name}'s role to {user.role_title}.", "info")

    return redirect(url_for('team.list_team'))

@team_bp.route('/audit-logs', methods=['GET'])
@login_required
@roles_required('super_admin', 'admin')
def audit_logs():
    logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(100).all()
    return render_template('team/audit_logs.html', logs=logs)
