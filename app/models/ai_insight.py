import json
from datetime import datetime
from app.extensions import db

INSIGHT_TYPES = ['next_best_action', 'risk_alert', 'property_match', 'churn_warning', 'opportunity', 'price_anomaly']

class AIInsight(db.Model):
    __tablename__ = 'ai_insights'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='CASCADE'), nullable=True, index=True)
    deal_id = db.Column(db.Integer, db.ForeignKey('deals.id', ondelete='CASCADE'), nullable=True, index=True)
    
    insight_type = db.Column(db.String(30), nullable=False, index=True) # next_best_action, risk_alert, etc.
    title = db.Column(db.String(255), nullable=False)
    summary = db.Column(db.Text, nullable=False) # The "WHY"
    recommended_action = db.Column(db.String(255), nullable=False) # The "WHAT ACTION"
    action_url = db.Column(db.String(255), nullable=True)
    
    confidence_score = db.Column(db.SmallInteger, nullable=False, default=85) # 0 to 100
    data_signals_json = db.Column(db.Text, nullable=True) # The "WHAT DATA" e.g. ["No contact in 48h", "Site visit completed", "Budget ₹1.2 Cr"]
    
    is_dismissed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    @property
    def data_signals(self):
        if not self.data_signals_json:
            return []
        try:
            return json.loads(self.data_signals_json)
        except Exception:
            return [s.strip() for s in self.data_signals_json.split(';') if s.strip()]

    @property
    def badge_color(self):
        colors = {
            'next_best_action': 'emerald',
            'risk_alert': 'red',
            'property_match': 'blue',
            'churn_warning': 'amber',
            'opportunity': 'purple',
            'price_anomaly': 'red'
        }
        return colors.get(self.insight_type, 'zinc')

    def __repr__(self):
        return f"<AIInsight #{self.id} [{self.insight_type}] {self.title}>"
