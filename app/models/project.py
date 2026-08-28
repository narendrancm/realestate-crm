import json
from datetime import datetime
from app.extensions import db

class Project(db.Model):
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    code = db.Column(db.String(50), nullable=False, index=True)
    developer_name = db.Column(db.String(150), nullable=True)
    location = db.Column(db.String(255), nullable=False, default='City Center')
    city = db.Column(db.String(100), nullable=False, default='Chennai', index=True)
    state = db.Column(db.String(50), nullable=False, default='Tamil Nadu')
    postal_code = db.Column(db.String(20), nullable=True)
    latitude = db.Column(db.Numeric(9, 6), nullable=True)
    longitude = db.Column(db.Numeric(9, 6), nullable=True)
    rera_id = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(30), nullable=False, default='under_construction') # pre_launch, under_construction, ready_to_move, completed
    total_towers = db.Column(db.Integer, nullable=False, default=1)
    total_units = db.Column(db.Integer, nullable=False, default=0)
    min_price = db.Column(db.Numeric(14, 2), nullable=True)
    max_price = db.Column(db.Numeric(14, 2), nullable=True)
    launch_date = db.Column(db.Date, nullable=True)
    possession_date = db.Column(db.Date, nullable=True)
    description = db.Column(db.Text, nullable=True)
    amenities_json = db.Column(db.Text, nullable=True) # JSON list e.g. ["Clubhouse", "Infinity Pool", "Gym", "Power Backup"]
    banner_url = db.Column(db.String(500), nullable=True)
    brochure_url = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    buildings = db.relationship('Building', backref='project', lazy=True, cascade="all, delete-orphan")
    units = db.relationship('InventoryUnit', backref='project', lazy=True, cascade="all, delete-orphan")
    site_visits = db.relationship('SiteVisit', backref='project', lazy=True)
    deals = db.relationship('Deal', backref='project', lazy=True)

    @property
    def amenities(self):
        if not self.amenities_json:
            return []
        try:
            return json.loads(self.amenities_json)
        except Exception:
            return [a.strip() for a in self.amenities_json.split(',') if a.strip()]

    @property
    def available_units_count(self):
        return sum(1 for u in self.units if u.status == 'available')

    @property
    def booked_units_count(self):
        return sum(1 for u in self.units if u.status in ['booked', 'sold'])

    @property
    def hold_units_count(self):
        return sum(1 for u in self.units if u.status == 'hold')

    def __repr__(self):
        return f"<Project #{self.id} {self.name} ({self.city})>"

class Building(db.Model):
    __tablename__ = 'buildings'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False) # e.g. "Tower A", "Block 1"
    code = db.Column(db.String(30), nullable=True, default='T1')
    total_floors = db.Column(db.Integer, nullable=False, default=10)
    units_per_floor = db.Column(db.Integer, nullable=False, default=4)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    floors = db.relationship('Floor', backref='building', lazy=True, cascade="all, delete-orphan", order_by='Floor.floor_number')
    units = db.relationship('InventoryUnit', backref='building', lazy=True)

    def __repr__(self):
        return f"<Building {self.name} (Project #{self.project_id})>"

class Floor(db.Model):
    __tablename__ = 'floors'

    id = db.Column(db.Integer, primary_key=True)
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id', ondelete='CASCADE'), nullable=False, index=True)
    floor_number = db.Column(db.Integer, nullable=False) # 1, 2, 3...
    name = db.Column(db.String(50), nullable=True) # e.g. "Ground Floor", "1st Floor", "Penthouse Level"

    # Relationships
    units = db.relationship('InventoryUnit', backref='floor', lazy=True, cascade="all, delete-orphan", order_by='InventoryUnit.unit_number')

    def __repr__(self):
        return f"<Floor {self.floor_number} (Building #{self.building_id})>"
