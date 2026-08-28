from datetime import datetime
from app.extensions import db

class Organization(db.Model):
    __tablename__ = 'organizations'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(100), nullable=False, unique=True, index=True)
    domain = db.Column(db.String(255), nullable=True)
    currency_code = db.Column(db.String(10), nullable=False, default='INR')
    currency_symbol = db.Column(db.String(10), nullable=False, default='₹')
    timezone = db.Column(db.String(50), nullable=False, default='Asia/Kolkata')
    phone = db.Column(db.String(30), nullable=True)
    email = db.Column(db.String(255), nullable=True)
    address = db.Column(db.Text, nullable=True)
    logo_url = db.Column(db.String(500), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    users = db.relationship('User', backref='organization', lazy=True, cascade="all, delete-orphan")
    contacts = db.relationship('Contact', backref='organization', lazy=True, cascade="all, delete-orphan")
    projects = db.relationship('Project', backref='organization', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Organization #{self.id} {self.name} [{self.slug}]>"
