from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db

# 8 Real Estate CRM Roles
ROLES = [
    'super_admin',
    'admin',
    'sales_manager',
    'sales_executive',
    'telecaller',
    'finance',
    'channel_partner',
    'analyst'
]

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=True, index=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default='sales_executive', index=True)
    phone = db.Column(db.String(30), nullable=True)
    avatar_url = db.Column(db.String(500), nullable=True)
    monthly_target = db.Column(db.Numeric(14, 2), nullable=True, default=0.00) # In organization currency
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    contacts = db.relationship('Contact', backref='owner_agent', lazy=True, foreign_keys='Contact.owner_agent_id')
    assigned_tasks = db.relationship('Task', backref='assigned_agent', lazy=True, foreign_keys='Task.assigned_to_agent_id')
    site_visits = db.relationship('SiteVisit', backref='salesperson', lazy=True, foreign_keys='SiteVisit.salesperson_id')
    deals = db.relationship('Deal', backref='salesperson', lazy=True, foreign_keys='Deal.salesperson_id')

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def role_title(self):
        return self.role.replace('_', ' ').title()

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    # RBAC Permission Helpers
    def has_role(self, *roles):
        if 'super_admin' == self.role:
            return True
        return self.role in roles

    @property
    def is_super_admin(self):
        return self.role == 'super_admin'

    @property
    def is_admin_or_manager(self):
        return self.role in ['super_admin', 'admin', 'sales_manager']

    @property
    def can_approve_discounts(self):
        return self.role in ['super_admin', 'admin', 'sales_manager', 'finance']

    @property
    def can_manage_inventory(self):
        return self.role in ['super_admin', 'admin', 'sales_manager']

    @property
    def can_manage_team(self):
        return self.role in ['super_admin', 'admin', 'sales_manager']

    @property
    def can_view_finance(self):
        return self.role in ['super_admin', 'admin', 'sales_manager', 'finance']

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
