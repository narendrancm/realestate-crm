from datetime import datetime
from app.extensions import db

class PropertyInterest(db.Model):
    __tablename__ = 'property_interests'
    __table_args__ = (
        db.UniqueConstraint('contact_id', 'property_id', name='uq_contact_property_interest'),
    )

    id = db.Column(db.Integer, primary_key=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='CASCADE'), nullable=False)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id', ondelete='CASCADE'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='interested') # interested, showing_scheduled, viewed, offer_made, not_interested
    scheduled_at = db.Column(db.DateTime, nullable=True)
    feedback = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self):
        return f"<PropertyInterest Contact #{self.contact_id} x Property #{self.property_id} ({self.status})>"
