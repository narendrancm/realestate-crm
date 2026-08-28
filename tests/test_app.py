import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from datetime import datetime, timedelta
from app import create_app
from app.extensions import db
from app.models import (
    Organization, User, Project, Building, Floor, InventoryUnit,
    Contact, SiteVisit, Deal, Negotiation, Booking, PaymentSchedule,
    ChannelPartner, Commission, Communication, Task, Activity
)
from app.services.ai import (
    get_priority_action_queue,
    parse_unstructured_enquiry,
    match_customer_with_inventory,
    scan_deal_risks,
    query_sales_copilot
)

from app.config import TestConfig

@pytest.fixture
def app():
    app = create_app(TestConfig)

    with app.app_context():
        db.create_all()
        # Seed test fixture
        org = Organization(name="Apex Test Corp", slug="apex-test")
        db.session.add(org)
        db.session.commit()

        admin = User(organization_id=org.id, first_name="Admin", last_name="User", email="admin@test.com", role="super_admin")
        admin.set_password("AdminPass123!")
        
        manager = User(organization_id=org.id, first_name="Manager", last_name="User", email="mgr@test.com", role="sales_manager")
        manager.set_password("MgrPass123!")

        exec_user = User(organization_id=org.id, first_name="Rep", last_name="User", email="rep@test.com", role="sales_executive")
        exec_user.set_password("RepPass123!")

        db.session.add_all([admin, manager, exec_user])
        db.session.commit()

        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def test_user_authentication_and_roles(app):
    with app.app_context():
        user = User.query.filter_by(email="admin@test.com").first()
        assert user is not None
        assert user.check_password("AdminPass123!") is True
        assert user.check_password("WrongPassword") is False
        assert user.is_super_admin is True
        assert user.is_admin_or_manager is True
        assert user.can_approve_discounts is True

        rep = User.query.filter_by(email="rep@test.com").first()
        assert rep.is_super_admin is False
        assert rep.is_admin_or_manager is False
        assert rep.can_approve_discounts is False

def test_zero_data_entry_nlp_parser(app):
    raw_message = "Hi, looking for a 3BHK around 1.2 Crore, east facing, in OMR Chennai. Want to visit this Saturday morning."
    parsed = parse_unstructured_enquiry(raw_message)
    
    assert parsed['configuration'] == '3BHK'
    assert parsed['facing'] == 'East'
    assert parsed['budget_max'] == 12000000.00
    assert parsed['location'] == 'OMR' or parsed['location'] == 'Chennai'
    assert parsed['site_visit_requested'] is True
    assert parsed['confidence'] >= 80

def test_property_matcher_algorithm(app):
    with app.app_context():
        org = Organization.query.first()
        proj = Project(organization_id=org.id, name="Test Heights", code="TH", city="Chennai", location="OMR")
        db.session.add(proj)
        db.session.flush()

        bld = Building(project_id=proj.id, name="Tower A")
        db.session.add(bld)
        db.session.flush()

        fl = Floor(building_id=bld.id, floor_number=1)
        db.session.add(fl)
        db.session.flush()

        u1 = InventoryUnit(
            organization_id=org.id,
            project_id=proj.id,
            building_id=bld.id,
            floor_id=fl.id,
            unit_number="A-101",
            unit_type="3BHK",
            carpet_area_sqft=1600,
            facing="East",
            base_price=12000000.00,
            total_price=12000000.00,
            status="available"
        )
        db.session.add(u1)
        db.session.commit()

        contact = Contact(
            organization_id=org.id,
            first_name="Karthik",
            last_name="Rajan",
            budget_min=10000000.00,
            budget_max=13000000.00,
            preferred_configurations="3BHK",
            preferred_facing="East"
        )
        db.session.add(contact)
        db.session.commit()

        matches = match_customer_with_inventory(contact, [u1])
        assert len(matches) == 1
        assert matches[0]['match_percent'] >= 90
        assert "Unit A-101" in matches[0]['pitch'] or "3BHK" in matches[0]['pitch']

def test_risk_radar_deal_monitoring(app):
    with app.app_context():
        org = Organization.query.first()
        rep = User.query.filter_by(role="sales_executive").first()
        
        c = Contact(
            organization_id=org.id,
            first_name="Stalled",
            last_name="Client",
            last_contacted_at=datetime.utcnow() - timedelta(days=10)
        )
        db.session.add(c)
        db.session.flush()

        d = Deal(
            organization_id=org.id,
            title="Stalled Deal",
            contact_id=c.id,
            salesperson_id=rep.id,
            stage="negotiation",
            deal_value=15000000.00,
            last_stage_change_at=datetime.utcnow() - timedelta(days=15)
        )
        db.session.add(d)
        db.session.commit()

        alerts = scan_deal_risks([d])
        assert len(alerts) >= 1
        assert alerts[0]['risk_level'] in ['critical', 'high', 'medium']

def test_sales_copilot_natural_query(app):
    with app.app_context():
        user = User.query.filter_by(email="admin@test.com").first()
        contacts = Contact.query.all()
        projects = Project.query.all()
        units = InventoryUnit.query.all()
        site_visits = SiteVisit.query.all()
        deals = Deal.query.all()
        bookings = Booking.query.all()
        users = User.query.all()
        
        res = query_sales_copilot("Who is most likely to book this week?", contacts, projects, units, site_visits, deals, bookings, users)
        assert len(res['answer']) > 20

def test_payment_schedule_and_receipt(app):
    with app.app_context():
        org = Organization.query.first()
        rep = User.query.first()
        c = Contact(organization_id=org.id, first_name="Payer", last_name="Client")
        db.session.add(c)
        db.session.flush()

        bk = Booking(
            organization_id=org.id,
            contact_id=c.id,
            salesperson_id=rep.id,
            booking_number="BK-TEST-001",
            booking_date=datetime.utcnow().date(),
            total_agreement_value=10000000.00
        )
        db.session.add(bk)
        db.session.flush()

        ps = PaymentSchedule(
            booking_id=bk.id,
            milestone_name="Token",
            due_date=datetime.utcnow().date(),
            amount=100000.00,
            paid_amount=0.00,
            status="pending"
        )
        db.session.add(ps)
        db.session.commit()

        assert ps.is_overdue is False
        ps.record_payment(100000.00, method="bank_transfer", reference="UTR-TEST-1234")
        assert ps.status == "received"
        assert ps.receipt_number.startswith("RCP-")
        assert ps.paid_amount == 100000.00
