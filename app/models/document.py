from datetime import datetime
from app.extensions import db

DOCUMENT_TYPES = ['brochure', 'floor_plan', 'cost_sheet', 'kyc', 'allotment_letter', 'agreement_draft', 'receipt', 'other']

class Document(db.Model):
    __tablename__ = 'documents'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id', ondelete='CASCADE'), nullable=True, index=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=True, index=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id', ondelete='SET NULL'), nullable=True, index=True)
    
    title = db.Column(db.String(255), nullable=False)
    doc_type = db.Column(db.String(50), nullable=False, default='other', index=True) # brochure, floor_plan, kyc, cost_sheet...
    file_url = db.Column(db.String(500), nullable=False)
    file_size_kb = db.Column(db.Integer, nullable=True, default=0)
    uploaded_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    uploaded_by = db.relationship('User', foreign_keys=[uploaded_by_user_id])
    contact = db.relationship('Contact', foreign_keys=[contact_id], backref='documents')
    project = db.relationship('Project', foreign_keys=[project_id], backref='documents')
    booking = db.relationship('Booking', foreign_keys=[booking_id], backref='documents')

    @property
    def icon_name(self):
        icons = {
            'brochure': 'book-open',
            'floor_plan': 'layout',
            'cost_sheet': 'calculator',
            'kyc': 'file-check',
            'allotment_letter': 'award',
            'agreement_draft': 'file-text',
            'receipt': 'receipt'
        }
        return icons.get(self.doc_type, 'file')

    def __repr__(self):
        return f"<Document #{self.id} '{self.title}' [{self.doc_type}]>"
