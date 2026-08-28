import json
from datetime import datetime
from app.extensions import db

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    
    action = db.Column(db.String(50), nullable=False, index=True) # create, update, delete, hold_unit, release_unit, discount_approval, stage_change, booking_created
    entity_type = db.Column(db.String(50), nullable=False, index=True) # Lead, Unit, Booking, Deal, Negotiation, User
    entity_id = db.Column(db.Integer, nullable=True, index=True)
    
    old_values_json = db.Column(db.Text, nullable=True)
    new_values_json = db.Column(db.Text, nullable=True)
    description = db.Column(db.String(255), nullable=True)
    
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])

    @property
    def old_values(self):
        if not self.old_values_json:
            return {}
        try:
            return json.loads(self.old_values_json)
        except Exception:
            return {}

    @property
    def new_values(self):
        if not self.new_values_json:
            return {}
        try:
            return json.loads(self.new_values_json)
        except Exception:
            return {}

    def __repr__(self):
        return f"<AuditLog #{self.id} {self.action} on {self.entity_type} #{self.entity_id} by User #{self.user_id}>"
