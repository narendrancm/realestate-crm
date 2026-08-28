from datetime import datetime
from app.extensions import db

LIFECYCLE_STAGES = [
    'new',
    'attempted',
    'contacted',
    'qualified',
    'site_visit_scheduled',
    'site_visit_completed',
    'negotiation',
    'booking',
    'won',
    'lost',
    'nurture'
]

TEMPERATURES = ['hot', 'warm', 'cold']
CONTACT_TYPES = ['buyer', 'seller', 'investor', 'channel_partner']
SOURCES = [
    'website',
    'whatsapp',
    'meta_ads',
    'google_ads',
    'channel_partner',
    'referral',
    'walk_in',
    'cold_call',
    'property_portal',
    'other'
]

class Contact(db.Model):
    __tablename__ = 'contacts'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Personal Identity
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=True, index=True)
    phone = db.Column(db.String(30), nullable=True, index=True)
    secondary_phone = db.Column(db.String(30), nullable=True)
    whatsapp_number = db.Column(db.String(30), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    occupation = db.Column(db.String(100), nullable=True)
    company_name = db.Column(db.String(150), nullable=True)
    
    # CRM Core
    contact_type = db.Column(db.String(30), nullable=False, default='buyer') # buyer, seller, investor, channel_partner
    source = db.Column(db.String(50), nullable=True, default='website', index=True)
    lifecycle_stage = db.Column(db.String(40), nullable=False, default='new', index=True)
    temperature = db.Column(db.String(20), nullable=False, default='warm', index=True) # hot, warm, cold
    
    # Sales Assignment
    owner_agent_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    channel_partner_id = db.Column(db.Integer, db.ForeignKey('channel_partners.id', ondelete='SET NULL'), nullable=True)
    
    # Explicit Customer Requirements for AI Matching
    preferred_project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'), nullable=True)
    budget_min = db.Column(db.Numeric(14, 2), nullable=True)
    budget_max = db.Column(db.Numeric(14, 2), nullable=True)
    preferred_configurations = db.Column(db.String(100), nullable=True) # e.g. "2BHK, 3BHK"
    preferred_facing = db.Column(db.String(50), nullable=True) # East, North, etc.
    preferred_location = db.Column(db.String(150), nullable=True)
    purchase_timeline = db.Column(db.String(50), nullable=True) # immediate, 1_month, 3_months, 6_months
    purpose_of_purchase = db.Column(db.String(50), nullable=True) # end_use, investment
    
    # AI Scores & Health
    lead_score = db.Column(db.Integer, nullable=False, default=50) # 0 to 100
    ai_priority_score = db.Column(db.Integer, nullable=False, default=50) # Calculated by Priority Queue
    lead_health = db.Column(db.Integer, nullable=False, default=70) # 0 to 100
    
    # Engagement Timestamps
    last_contacted_at = db.Column(db.DateTime, nullable=True)
    next_follow_up_at = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    lost_reason = db.Column(db.String(255), nullable=True)
    tags = db.Column(db.String(255), nullable=True)
    
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    activities = db.relationship('Activity', backref='contact', lazy=True, cascade="all, delete-orphan", order_by='Activity.occurred_at.desc()')
    communications = db.relationship('Communication', backref='contact', lazy=True, cascade="all, delete-orphan", order_by='Communication.occurred_at.desc()')
    site_visits = db.relationship('SiteVisit', backref='contact', lazy=True, cascade="all, delete-orphan", order_by='SiteVisit.scheduled_at.desc()')
    deals = db.relationship('Deal', backref='contact', lazy=True, cascade="all, delete-orphan")
    bookings = db.relationship('Booking', backref='contact', lazy=True)
    ai_insights = db.relationship('AIInsight', backref='contact', lazy=True, cascade="all, delete-orphan")
    tasks = db.relationship('Task', backref='related_contact', lazy=True, foreign_keys='Task.related_contact_id')
    preferred_project = db.relationship('Project', foreign_keys=[preferred_project_id])

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def stage_title(self):
        return self.lifecycle_stage.replace('_', ' ').title()

    @property
    def temperature_badge_color(self):
        colors = {'hot': 'red', 'warm': 'amber', 'cold': 'blue'}
        return colors.get(self.temperature, 'zinc')

    def __repr__(self):
        return f"<Contact #{self.id} {self.full_name} ({self.lifecycle_stage})>"
