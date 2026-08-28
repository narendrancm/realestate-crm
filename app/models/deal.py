from datetime import datetime
from app.extensions import db

PIPELINE_STAGES = [
    'new',
    'contacted',
    'qualified',
    'site_visit',
    'negotiation',
    'booking',
    'won',
    'lost'
]

DISCOUNT_APPROVAL_STATUSES = ['not_required', 'pending_manager', 'approved', 'rejected']

class Deal(db.Model):
    __tablename__ = 'deals'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='CASCADE'), nullable=False, index=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'), nullable=True, index=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('inventory_units.id', ondelete='SET NULL'), nullable=True)
    salesperson_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    
    stage = db.Column(db.String(30), nullable=False, default='new', index=True)
    deal_value = db.Column(db.Numeric(14, 2), nullable=False)
    expected_close_date = db.Column(db.Date, nullable=True)
    probability_percent = db.Column(db.SmallInteger, nullable=False, default=30)
    
    # Deal Health & Risk Radar
    health_score = db.Column(db.SmallInteger, nullable=False, default=75) # 0 to 100
    risk_level = db.Column(db.String(20), nullable=False, default='low') # low, medium, high, critical
    risk_factors = db.Column(db.String(255), nullable=True)
    days_in_stage = db.Column(db.Integer, nullable=False, default=0)
    last_stage_change_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    negotiations = db.relationship('Negotiation', backref='deal', lazy=True, cascade="all, delete-orphan")
    bookings = db.relationship('Booking', backref='deal', lazy=True)
    ai_insights = db.relationship('AIInsight', backref='deal', lazy=True)

    @property
    def stage_title(self):
        return self.stage.replace('_', ' ').title()

    @property
    def risk_badge_color(self):
        colors = {'low': 'emerald', 'medium': 'amber', 'high': 'red', 'critical': 'purple'}
        return colors.get(self.risk_level, 'zinc')

    def __repr__(self):
        return f"<Deal #{self.id} '{self.title}' [{self.stage}] - ₹{self.deal_value:,.2f}>"

class Negotiation(db.Model):
    __tablename__ = 'negotiations'

    id = db.Column(db.Integer, primary_key=True)
    deal_id = db.Column(db.Integer, db.ForeignKey('deals.id', ondelete='CASCADE'), nullable=False, index=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('inventory_units.id', ondelete='SET NULL'), nullable=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='CASCADE'), nullable=True)
    salesperson_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    
    original_price = db.Column(db.Numeric(14, 2), nullable=True)
    quoted_price = db.Column(db.Numeric(14, 2), nullable=False)
    discount_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0.00)
    discount_percent = db.Column(db.Numeric(5, 2), nullable=False, default=0.00)
    offer_price = db.Column(db.Numeric(14, 2), nullable=False)
    
    # Anomaly Detection & Approvals
    discount_status = db.Column(db.String(30), nullable=False, default='not_required') # not_required, pending_manager, approved, rejected
    is_anomaly = db.Column(db.Boolean, nullable=False, default=False)
    anomaly_reason = db.Column(db.String(255), nullable=True)
    
    approval_manager_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    manager_notes = db.Column(db.Text, nullable=True)
    payment_plan_type = db.Column(db.String(50), nullable=False, default='construction_linked')
    
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    approval_manager = db.relationship('User', foreign_keys=[approval_manager_id])
    salesperson = db.relationship('User', foreign_keys=[salesperson_id])

    def __repr__(self):
        return f"<Negotiation #{self.id} Deal #{self.deal_id} [Offer: ₹{self.offer_price:,.2f} ({self.discount_status})]>"
