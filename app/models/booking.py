from datetime import datetime
from app.extensions import db

BOOKING_STATUSES = ['provisional', 'confirmed', 'registered', 'cancelled']
PAYMENT_STATUSES = ['pending', 'upcoming', 'received', 'overdue', 'waived']
PAYMENT_METHODS = ['bank_transfer', 'cheque', 'upi', 'credit_card', 'demand_draft', 'net_banking']

class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    deal_id = db.Column(db.Integer, db.ForeignKey('deals.id', ondelete='SET NULL'), nullable=True, index=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('inventory_units.id', ondelete='SET NULL'), nullable=True, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='CASCADE'), nullable=False, index=True)
    salesperson_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    channel_partner_id = db.Column(db.Integer, db.ForeignKey('channel_partners.id', ondelete='SET NULL'), nullable=True)
    
    booking_number = db.Column(db.String(100), nullable=False, unique=True, index=True)
    booking_date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    total_agreement_value = db.Column(db.Numeric(14, 2), nullable=False)
    booking_token_amount = db.Column(db.Numeric(14, 2), nullable=True, default=100000.00)
    status = db.Column(db.String(30), nullable=False, default='provisional', index=True) # provisional, confirmed, registered, cancelled
    
    payment_plan_name = db.Column(db.String(100), nullable=False, default='Construction Linked Plan (CLP)')
    allotment_letter_generated = db.Column(db.Boolean, nullable=False, default=False)
    remarks = db.Column(db.Text, nullable=True)
    
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    payment_schedules = db.relationship('PaymentSchedule', backref='booking', lazy=True, cascade="all, delete-orphan", order_by='PaymentSchedule.due_date.asc()')
    unit = db.relationship('InventoryUnit', foreign_keys=[unit_id])
    salesperson = db.relationship('User', foreign_keys=[salesperson_id])
    channel_partner = db.relationship('ChannelPartner', foreign_keys=[channel_partner_id])

    @property
    def total_paid_amount(self):
        return sum(ps.paid_amount for ps in self.payment_schedules if ps.paid_amount)

    @property
    def outstanding_amount(self):
        return max(0, float(self.total_agreement_value) - float(self.total_paid_amount))

    @property
    def status_badge_color(self):
        colors = {'provisional': 'amber', 'confirmed': 'emerald', 'registered': 'purple', 'cancelled': 'red'}
        return colors.get(self.status, 'zinc')

    def __repr__(self):
        return f"<Booking #{self.booking_number} Unit #{self.unit_id} [₹{self.total_agreement_value:,.2f}]>"

class PaymentSchedule(db.Model):
    __tablename__ = 'payment_schedules'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id', ondelete='CASCADE'), nullable=False, index=True)
    milestone_name = db.Column(db.String(100), nullable=False) # e.g. "Booking Token", "10% Agreement Signing", "Plinth Completion"
    due_date = db.Column(db.Date, nullable=False, index=True)
    milestone_percentage = db.Column(db.Numeric(5, 2), nullable=True) # e.g. 10.00
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    paid_amount = db.Column(db.Numeric(14, 2), nullable=False, default=0.00)
    status = db.Column(db.String(20), nullable=False, default='pending', index=True) # pending, upcoming, received, overdue, waived
    
    receipt_number = db.Column(db.String(100), nullable=True)
    payment_method = db.Column(db.String(50), nullable=True)
    transaction_reference = db.Column(db.String(150), nullable=True)
    payment_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.Text, nullable=True)

    @property
    def is_overdue(self):
        if self.status == 'received' or self.status == 'waived':
            return False
        return self.due_date < datetime.utcnow().date()

    @property
    def status_badge_color(self):
        if self.is_overdue:
            return 'red'
        colors = {'received': 'emerald', 'upcoming': 'blue', 'pending': 'amber', 'waived': 'zinc'}
        return colors.get(self.status, 'zinc')

    def record_payment(self, paid_amt, method='bank_transfer', reference=None, notes=None):
        import uuid
        self.paid_amount = float(self.paid_amount or 0) + float(paid_amt)
        if self.paid_amount >= float(self.amount):
            self.status = 'received'
        self.payment_method = method
        self.transaction_reference = reference
        self.payment_date = datetime.utcnow().date()
        if not self.receipt_number:
            self.receipt_number = f"RCP-{datetime.utcnow().year}-{str(uuid.uuid4().hex[:6]).upper()}"
        if notes:
            self.notes = notes

    def __repr__(self):
        return f"<PaymentSchedule #{self.id} {self.milestone_name} (₹{self.amount:,.2f}) [{self.status}]>"
