from datetime import datetime
from app.extensions import db

class Property(db.Model):
    __tablename__ = 'properties'

    id = db.Column(db.Integer, primary_key=True)
    address_line1 = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(50), nullable=False)
    postal_code = db.Column(db.String(10), nullable=False)
    latitude = db.Column(db.Numeric(9, 6), nullable=True)
    longitude = db.Column(db.Numeric(9, 6), nullable=True)
    price = db.Column(db.Numeric(12, 2), nullable=False)
    bedrooms = db.Column(db.SmallInteger, nullable=True)
    bathrooms = db.Column(db.Numeric(3, 1), nullable=True)
    square_feet = db.Column(db.Integer, nullable=True)
    property_type = db.Column(db.String(20), nullable=True) # single_family, condo, multi_family, land, townhouse
    status = db.Column(db.String(20), nullable=False, default='active') # active, pending, under_contract, sold, off_market, expired, withdrawn
    listing_agent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    seller_contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id'), nullable=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    images = db.relationship('PropertyImage', backref='property', lazy=True, cascade="all, delete-orphan")
    interests = db.relationship('PropertyInterest', backref='property', lazy=True, cascade="all, delete-orphan")
    transactions = db.relationship('Transaction', backref='property', lazy=True, foreign_keys='Transaction.property_id')

    @property
    def primary_image_url(self):
        primary = next((img for img in self.images if img.is_primary), None)
        if primary:
            return primary.url
        if self.images:
            return self.images[0].url
        return '/static/images/placeholder_property.jpg'

    @property
    def full_address(self):
        return f"{self.address_line1}, {self.city}, {self.state} {self.postal_code}"

    def __repr__(self):
        return f"<Property #{self.id} {self.address_line1} (${self.price:,.2f})>"
