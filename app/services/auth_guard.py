import json
from functools import wraps
from flask import abort, flash, redirect, url_for, request
from flask_login import current_user
from app.extensions import db
from app.models.audit_log import AuditLog

def roles_required(*allowed_roles):
    """
    Decorator to enforce granular RBAC authorization on route handlers.
    Super admin bypasses all role checks.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login', next=request.url))
            
            if current_user.role == 'super_admin':
                return f(*args, **kwargs)
                
            if current_user.role not in allowed_roles:
                flash(f"Access Denied: You do not have permission ({current_user.role_title}) to access this resource.", "error")
                return redirect(url_for('dashboard.index'))
                
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def get_tenant_query(model_class):
    """
    Returns a query strictly scoped to current user's organization.
    If the user is a sales executive or telecaller and the model has owner/assigned field,
    can be optionally scoped further.
    """
    query = model_class.query
    if hasattr(model_class, 'organization_id') and current_user.is_authenticated and current_user.organization_id:
        query = query.filter(model_class.organization_id == current_user.organization_id)
    return query

def log_audit(action, entity_type, entity_id=None, old_values=None, new_values=None, description=None):
    """
    Creates an immutable audit log entry for enterprise compliance and security auditing.
    """
    try:
        user_id = current_user.id if current_user.is_authenticated else None
        org_id = current_user.organization_id if current_user.is_authenticated else None
        
        audit_entry = AuditLog(
            organization_id=org_id,
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values_json=json.dumps(old_values) if old_values else None,
            new_values_json=json.dumps(new_values) if new_values else None,
            description=description,
            ip_address=request.remote_addr if request else None,
            user_agent=request.user_agent.string[:250] if request and request.user_agent else None
        )
        db.session.add(audit_entry)
        db.session.commit()
    except Exception as e:
        # Prevent audit failure from crashing main transaction
        db.session.rollback()
