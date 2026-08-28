from datetime import datetime
from app.extensions import db

TASK_PRIORITIES = ['urgent', 'high', 'medium', 'low']
TASK_STATUSES = ['pending', 'completed', 'overdue', 'cancelled']

class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=True, index=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    due_date = db.Column(db.DateTime, nullable=True, index=True)
    priority = db.Column(db.String(20), nullable=False, default='medium', index=True) # urgent, high, medium, low
    status = db.Column(db.String(20), nullable=False, default='pending', index=True) # pending, completed, overdue, cancelled
    
    assigned_to_agent_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Nullable FKs by design - contextual linking
    related_contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='SET NULL'), nullable=True, index=True)
    related_property_id = db.Column(db.Integer, db.ForeignKey('properties.id', ondelete='SET NULL'), nullable=True)
    related_project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'), nullable=True)
    related_unit_id = db.Column(db.Integer, db.ForeignKey('inventory_units.id', ondelete='SET NULL'), nullable=True)
    related_deal_id = db.Column(db.Integer, db.ForeignKey('deals.id', ondelete='SET NULL'), nullable=True)
    related_transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id', ondelete='SET NULL'), nullable=True)
    
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    related_property = db.relationship('Property', foreign_keys=[related_property_id])
    related_project = db.relationship('Project', foreign_keys=[related_project_id])
    related_unit = db.relationship('InventoryUnit', foreign_keys=[related_unit_id])
    related_deal = db.relationship('Deal', foreign_keys=[related_deal_id])
    related_transaction = db.relationship('Transaction', foreign_keys=[related_transaction_id])

    @property
    def is_overdue(self):
        if self.status == 'completed' or self.status == 'cancelled':
            return False
        if not self.due_date:
            return False
        return self.due_date < datetime.utcnow()

    @property
    def priority_badge_color(self):
        colors = {'urgent': 'red', 'high': 'amber', 'medium': 'blue', 'low': 'zinc'}
        return colors.get(self.priority, 'zinc')

    def __repr__(self):
        return f"<Task #{self.id} '{self.title}' [{self.status}]>"
