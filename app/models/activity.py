from datetime import datetime
from app.extensions import db

class Activity(db.Model):
    __tablename__ = 'activities'

    id = db.Column(db.Integer, primary_key=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='CASCADE'), nullable=False, index=True)
    agent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    type = db.Column(db.String(30), nullable=False) # call, email, meeting, note, showing, whatsapp, site_visit, stage_change
    title = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    occurred_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Relationships
    agent = db.relationship('User', foreign_keys=[agent_id])

    @property
    def icon_name(self):
        icons = {
            'call': 'phone',
            'email': 'mail',
            'meeting': 'users',
            'showing': 'eye',
            'note': 'file-text',
            'whatsapp': 'message-circle',
            'site_visit': 'map-pin',
            'stage_change': 'git-commit'
        }
        return icons.get(self.type, 'activity')

    def __repr__(self):
        return f"<Activity {self.type} for Contact #{self.contact_id}>"
