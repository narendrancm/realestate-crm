from datetime import datetime
from app.extensions import db

UNIT_STATUSES = ['available', 'hold', 'blocked', 'booked', 'sold']
UNIT_TYPES = ['1BHK', '2BHK', '3BHK', '4BHK', 'Penthouse', 'Villa', 'Plot', 'Studio']
FACINGS = ['East', 'West', 'North', 'South', 'North-East', 'North-West', 'South-East', 'South-West']

class InventoryUnit(db.Model):
    __tablename__ = 'inventory_units'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False, index=True)
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id', ondelete='CASCADE'), nullable=False, index=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='CASCADE'), nullable=False, index=True)
    
    unit_number = db.Column(db.String(50), nullable=False, index=True) # e.g. "A-101", "B-1402"
    unit_type = db.Column(db.String(30), nullable=False, default='3BHK') # 1BHK, 2BHK, 3BHK, 4BHK, Penthouse
    bedrooms = db.Column(db.SmallInteger, nullable=False, default=3)
    bathrooms = db.Column(db.Numeric(3, 1), nullable=False, default=2.0)
    balconies = db.Column(db.SmallInteger, nullable=True, default=2)
    carpet_area_sqft = db.Column(db.Integer, nullable=False, default=1200)
    super_builtup_sqft = db.Column(db.Integer, nullable=True)
    facing = db.Column(db.String(30), nullable=False, default='East') # East, North, North-East...
    
    # Financials
    base_price = db.Column(db.Numeric(14, 2), nullable=False)
    floor_rise_rate = db.Column(db.Numeric(10, 2), nullable=True, default=0.00)
    premium_location_charge = db.Column(db.Numeric(12, 2), nullable=True, default=0.00)
    total_price = db.Column(db.Numeric(14, 2), nullable=False)
    
    # Status & Hold Workflow
    status = db.Column(db.String(20), nullable=False, default='available', index=True) # available, hold, blocked, booked, sold
    hold_by_contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='SET NULL'), nullable=True)
    hold_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    hold_expires_at = db.Column(db.DateTime, nullable=True)
    hold_token_amount = db.Column(db.Numeric(12, 2), nullable=True)
    
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    hold_by_contact = db.relationship('Contact', foreign_keys=[hold_by_contact_id], backref='held_units')
    hold_by_user = db.relationship('User', foreign_keys=[hold_by_user_id], backref='held_units_by_agent')
    deals = db.relationship('Deal', backref='unit', lazy=True)
    site_visits = db.relationship('SiteVisit', backref='unit', lazy=True)

    @property
    def is_available(self):
        if self.status != 'available':
            return False
        return True

    @property
    def status_badge_color(self):
        colors = {
            'available': 'emerald',
            'hold': 'amber',
            'blocked': 'purple',
            'booked': 'blue',
            'sold': 'zinc'
        }
        return colors.get(self.status, 'zinc')

    def __repr__(self):
        return f"<InventoryUnit {self.unit_number} [{self.unit_type}] - {self.status}>"
