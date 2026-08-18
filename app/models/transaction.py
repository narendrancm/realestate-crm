from datetime import datetime
from app.extensions import db

class Transaction(db.Model):
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('properties.id'), nullable=False)
    buyer_contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id'), nullable=False)
    seller_contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id'), nullable=False)
    listing_agent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    buyer_agent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    stage = db.Column(db.String(20), nullable=False, default='offer_submitted')
    # offer_submitted, offer_accepted, under_contract, inspection, appraisal, financing, clear_to_close, closed, fell_through
    
    offer_price = db.Column(db.Numeric(12, 2), nullable=True)
    sale_price = db.Column(db.Numeric(12, 2), nullable=True)
    commission_rate = db.Column(db.Numeric(4, 2), nullable=True) # e.g. 2.50 for 2.5%
    commission_amount = db.Column(db.Numeric(12, 2), nullable=True)
    contract_date = db.Column(db.Date, nullable=True)
    closing_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships with explicit foreign_keys to prevent ambiguity error
    buyer_contact = db.relationship('Contact', foreign_keys=[buyer_contact_id], backref='transactions_as_buyer')
    seller_contact = db.relationship('Contact', foreign_keys=[seller_contact_id], backref='transactions_as_seller')
    listing_agent = db.relationship('User', foreign_keys=[listing_agent_id], backref='transactions_as_listing_agent')
    buyer_agent = db.relationship('User', foreign_keys=[buyer_agent_id], backref='transactions_as_buyer_agent')

    def __repr__(self):
        return f"<Transaction #{self.id} Property #{self.property_id} [{self.stage}]>"
