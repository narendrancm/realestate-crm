from datetime import datetime
from app.extensions import db

VISIT_STATUSES = ['scheduled', 'confirmed', 'completed', 'no_show', 'cancelled', 'rescheduled']
BUDGET_REACTIONS = ['within_budget', 'expensive', 'negotiable', 'under_budget']
OBJECTION_TYPES = ['price', 'location', 'layout', 'amenities', 'possession_timeline', 'loan_eligibility', 'vaastu_facing', 'other']

class SiteVisit(db.Model):
    __tablename__ = 'site_visits'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='CASCADE'), nullable=False, index=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False, index=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('inventory_units.id', ondelete='SET NULL'), nullable=True)
    salesperson_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    
    scheduled_at = db.Column(db.DateTime, nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False, default='scheduled', index=True)
    
    # Logistics
    pickup_required = db.Column(db.Boolean, nullable=False, default=False)
    pickup_location = db.Column(db.String(255), nullable=True)
    cab_driver_details = db.Column(db.String(255), nullable=True)
    
    # Post-Visit Feedback & Deal Progression
    interest_level = db.Column(db.SmallInteger, nullable=True) # 1 (Lowest) to 5 (Highest)
    budget_reaction = db.Column(db.String(30), nullable=True) # within_budget, expensive, negotiable...
    objections = db.Column(db.String(255), nullable=True) # Comma-separated or JSON list
    preferred_unit_number = db.Column(db.String(50), nullable=True)
    next_action = db.Column(db.String(255), nullable=True)
    purchase_timeline = db.Column(db.String(50), nullable=True)
    feedback_notes = db.Column(db.Text, nullable=True)
    
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def status_badge_color(self):
        colors = {
            'scheduled': 'blue',
            'confirmed': 'purple',
            'completed': 'emerald',
            'no_show': 'red',
            'cancelled': 'zinc',
            'rescheduled': 'amber'
        }
        return colors.get(self.status, 'zinc')

    def __repr__(self):
        return f"<SiteVisit #{self.id} Contact #{self.contact_id} Project #{self.project_id} [{self.status}]>"
