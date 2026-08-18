from datetime import datetime
from app.extensions import db

class Contact(db.Model):
    __tablename__ = 'contacts'

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    contact_type = db.Column(db.String(10), nullable=True) # buyer, seller, renter, landlord
    source = db.Column(db.String(20), nullable=True) # referral, website, zillow, open_house, cold_call, social, other
    lifecycle_stage = db.Column(db.String(20), nullable=False, default='new') # new, contacted, qualified, nurturing, client, past_client, lost
    temperature = db.Column(db.String(10), nullable=True, default='warm') # hot, warm, cold
    owner_agent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    last_contacted_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    activities = db.relationship('Activity', backref='contact', lazy=True, cascade="all, delete-orphan")
    property_interests = db.relationship('PropertyInterest', backref='contact', lazy=True, cascade="all, delete-orphan")
    properties_sold = db.relationship('Property', backref='seller_contact', lazy=True, foreign_keys='Property.seller_contact_id')

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __repr__(self):
        return f"<Contact {self.full_name} ({self.lifecycle_stage})>"
