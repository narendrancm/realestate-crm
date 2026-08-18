from datetime import datetime
from app.extensions import db

class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    due_date = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='pending') # pending, completed, overdue, cancelled
    assigned_to_agent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Nullable FKs by design - application layer context
    related_contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id'), nullable=True)
    related_property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=True)
    related_transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=True)
    
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    related_contact = db.relationship('Contact', foreign_keys=[related_contact_id], backref='tasks')
    related_property = db.relationship('Property', foreign_keys=[related_property_id], backref='tasks')
    related_transaction = db.relationship('Transaction', foreign_keys=[related_transaction_id], backref='tasks')

    def __repr__(self):
        return f"<Task #{self.id} '{self.title}' [{self.status}]>"
