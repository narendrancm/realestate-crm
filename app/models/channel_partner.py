from datetime import datetime
from app.extensions import db

CP_TIERS = ['platinum', 'gold', 'silver']
COMMISSION_STATUSES = ['eligible', 'approved', 'paid', 'cancelled']

class ChannelPartner(db.Model):
    __tablename__ = 'channel_partners'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    firm_name = db.Column(db.String(150), nullable=False)
    contact_person = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=False, index=True)
    rera_registration = db.Column(db.String(100), nullable=True)
    tier = db.Column(db.String(20), nullable=False, default='silver') # platinum, gold, silver
    commission_rate_percent = db.Column(db.Numeric(4, 2), nullable=False, default=2.00) # e.g. 2.00%
    bank_details = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    contacts = db.relationship('Contact', backref='referred_by_partner', lazy=True)
    commissions = db.relationship('Commission', backref='partner', lazy=True, cascade="all, delete-orphan")

    @property
    def total_commission_earned(self):
        return sum(c.commission_amount for c in self.commissions if c.status in ['approved', 'paid'])

    @property
    def pending_commission(self):
        return sum(c.commission_amount for c in self.commissions if c.status in ['eligible', 'approved'])

    @property
    def paid_commission(self):
        return sum(c.commission_amount for c in self.commissions if c.status == 'paid')

    def __repr__(self):
        return f"<ChannelPartner #{self.id} {self.firm_name} ({self.tier})>"

class Commission(db.Model):
    __tablename__ = 'commissions'

    id = db.Column(db.Integer, primary_key=True)
    channel_partner_id = db.Column(db.Integer, db.ForeignKey('channel_partners.id', ondelete='CASCADE'), nullable=False, index=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id', ondelete='CASCADE'), nullable=False, index=True)
    agreement_value = db.Column(db.Numeric(14, 2), nullable=False)
    commission_rate = db.Column(db.Numeric(4, 2), nullable=False) # e.g. 2.00%
    commission_amount = db.Column(db.Numeric(12, 2), nullable=False)
    status = db.Column(db.String(30), nullable=False, default='eligible', index=True) # eligible, approved, paid, cancelled
    approved_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    paid_date = db.Column(db.Date, nullable=True)
    payout_reference = db.Column(db.String(150), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    booking = db.relationship('Booking', foreign_keys=[booking_id])
    approved_by = db.relationship('User', foreign_keys=[approved_by_user_id])

    def __repr__(self):
        return f"<Commission #{self.id} Partner #{self.channel_partner_id} (₹{self.commission_amount:,.2f}) [{self.status}]>"
