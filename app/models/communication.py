from datetime import datetime
from app.extensions import db

CHANNELS = ['whatsapp', 'email', 'sms', 'call']
DIRECTIONS = ['inbound', 'outbound']

class Communication(db.Model):
    __tablename__ = 'communications'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='CASCADE'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    
    channel = db.Column(db.String(20), nullable=False, index=True) # whatsapp, email, sms, call
    direction = db.Column(db.String(20), nullable=False, default='outbound') # inbound, outbound
    subject = db.Column(db.String(255), nullable=True)
    message_body = db.Column(db.Text, nullable=False)
    duration_seconds = db.Column(db.Integer, nullable=True) # For calls
    status = db.Column(db.String(20), nullable=False, default='sent') # sent, delivered, read, completed, failed
    ai_generated = db.Column(db.Boolean, nullable=False, default=False)
    
    occurred_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])

    @property
    def channel_icon(self):
        icons = {
            'whatsapp': 'message-circle',
            'email': 'mail',
            'sms': 'message-square',
            'call': 'phone-call'
        }
        return icons.get(self.channel, 'message-square')

    def __repr__(self):
        return f"<Communication #{self.id} {self.channel.upper()} to Contact #{self.contact_id}>"
