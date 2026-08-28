import os
from datetime import datetime, timedelta
from app.extensions import db
from app.models import (
    Organization, User, Project, Building, Floor, InventoryUnit,
    Contact, SiteVisit, Deal, Negotiation, Booking, PaymentSchedule,
    ChannelPartner, Commission, Communication, Task, AIInsight, AuditLog, Activity
)

def seed_if_empty():
    """Seeds baseline organization, personas, and inventory if database is empty."""
    try:
        if Organization.query.first():
            return
        
        # 1. Organization
        org = Organization(
            name="Apex Real Estate Living",
            slug="apex-living",
            domain="apexrealestate.com",
            currency_code="INR",
            currency_symbol="₹",
            phone="+91 44 2819 0000",
            email="sales@apexrealestate.com",
            address="Apex Tower, OMR IT Expressway, Chennai, TN"
        )
        db.session.add(org)
        db.session.commit()

        # 2. Users / Personas
        admin = User(
            organization_id=org.id,
            first_name="Alexandra",
            last_name="Vance",
            email="admin@apex.com",
            role="super_admin",
            phone="9840100100",
            monthly_target=25000000.00
        )
        admin.set_password("AdminPass123!")

        manager = User(
            organization_id=org.id,
            first_name="Marcus",
            last_name="Sterling",
            email="marcus@apex.com",
            role="sales_manager",
            phone="9840100200",
            monthly_target=20000000.00
        )
        manager.set_password("AgentPass123!")

        exec1 = User(
            organization_id=org.id,
            first_name="Priya",
            last_name="Sharma",
            email="priya@apex.com",
            role="sales_executive",
            phone="9840100300",
            monthly_target=10000000.00
        )
        exec1.set_password("SalesPass123!")

        exec2 = User(
            organization_id=org.id,
            first_name="Rahul",
            last_name="Verma",
            email="rahul@apex.com",
            role="sales_executive",
            phone="9840100400",
            monthly_target=10000000.00
        )
        exec2.set_password("SalesPass123!")

        finance = User(
            organization_id=org.id,
            first_name="Vikram",
            last_name="Joshi",
            email="finance@apex.com",
            role="finance",
            phone="9840100500"
        )
        finance.set_password("FinancePass123!")

        db.session.add_all([admin, manager, exec1, exec2, finance])
        db.session.commit()

        # 3. Projects
        p1 = Project(
            organization_id=org.id,
            name="Apex Horizon Heights",
            code="AHH",
            project_type="residential_tower",
            status="active",
            location="OMR IT Expressway",
            city="Chennai",
            state="Tamil Nadu",
            rera_id="TN/RERA/2026/0182",
            hero_image_url="https://images.unsplash.com/photo-1545324418-cc1a3fa10c00?w=1200&auto=format&fit=crop&q=80",
            description="Ultra-luxury 2BHK, 3BHK & 4BHK architectural towers overlooking the bay."
        )
        db.session.add(p1)
        db.session.commit()

        # 4. Building & Floors
        b1 = Building(project_id=p1.id, name="Tower Alpha", total_floors=10)
        db.session.add(b1)
        db.session.commit()

        for f_num in range(1, 11):
            floor = Floor(building_id=b1.id, floor_number=f_num)
            db.session.add(floor)
            db.session.flush()

            for u_idx, (u_type, carpet, price, facing) in enumerate([
                ('2BHK', 1150, 8500000.00, 'East'),
                ('3BHK', 1650, 13500000.00, 'North-East'),
                ('3BHK', 1800, 15000000.00, 'East'),
                ('4BHK', 2450, 22000000.00, 'North')
            ], start=1):
                unit_num = f"A-{f_num}0{u_idx}"
                status = 'available'
                if f_num == 3 and u_idx == 2:
                    status = 'hold'
                elif f_num == 4 and u_idx == 1:
                    status = 'booked'
                
                u = InventoryUnit(
                    organization_id=org.id,
                    project_id=p1.id,
                    building_id=b1.id,
                    floor_id=floor.id,
                    unit_number=unit_num,
                    unit_type=u_type,
                    carpet_area_sqft=carpet,
                    facing=facing,
                    base_price=price,
                    total_price=price + (f_num * 50000.00),
                    status=status
                )
                db.session.add(u)

        # 5. Contacts
        c1 = Contact(
            organization_id=org.id,
            first_name="Rohan",
            last_name="Mehta",
            email="rohan.mehta@gmail.com",
            phone="9876543210",
            lifecycle_stage="site_visit_scheduled",
            temperature="hot",
            budget_min=12000000.00,
            budget_max=16000000.00,
            preferred_configuration="3BHK",
            owner_agent_id=exec1.id
        )
        c2 = Contact(
            organization_id=org.id,
            first_name="Anita",
            last_name="Deshmukh",
            email="anita.deshmukh@yahoo.com",
            phone="9845112233",
            lifecycle_stage="negotiation",
            temperature="hot",
            budget_min=14000000.00,
            budget_max=18000000.00,
            preferred_configuration="3BHK",
            owner_agent_id=exec1.id
        )
        db.session.add_all([c1, c2])
        db.session.commit()

        # 6. Deals & Site Visits
        d1 = Deal(
            organization_id=org.id,
            title="Anita Deshmukh - Tower Alpha 3BHK",
            contact_id=c2.id,
            salesperson_id=exec1.id,
            project_id=p1.id,
            stage="negotiation",
            deal_value=15000000.00,
            probability=85
        )
        db.session.add(d1)
        db.session.commit()

        v1 = SiteVisit(
            organization_id=org.id,
            contact_id=c1.id,
            project_id=p1.id,
            salesperson_id=exec1.id,
            scheduled_time=datetime.utcnow() + timedelta(days=1, hours=2),
            status="scheduled",
            cab_required=True,
            pickup_location="Adyar, Chennai",
            notes="Interested in east-facing 3BHK on higher floors."
        )
        db.session.add(v1)

        # 7. Channel Partner
        cp = ChannelPartner(
            organization_id=org.id,
            firm_name="Metro Realty Advisors",
            contact_person="Rajesh Sharma",
            phone="9840112233",
            email="rajesh@metrorealty.com",
            tier="gold",
            commission_rate_percent=2.5,
            rera_registration="RERA/TN/CP/2026/0991",
            total_commission_earned=375000.00,
            pending_commission=125000.00
        )
        db.session.add(cp)
        db.session.commit()

        # 8. Booking & CLP Milestones
        booked_unit = InventoryUnit.query.filter_by(status='booked').first()
        if booked_unit:
            booking = Booking(
                organization_id=org.id,
                contact_id=c2.id,
                unit_id=booked_unit.id,
                project_id=p1.id,
                salesperson_id=exec1.id,
                channel_partner_id=cp.id,
                booking_number="BK-2026-001",
                base_price=booked_unit.base_price,
                floor_rise=200000.00,
                plc=150000.00,
                effective_price=booked_unit.total_price,
                token_amount_paid=500000.00,
                status="confirmed"
            )
            db.session.add(booking)
            db.session.flush()

            milestones = [
                ("10% on Booking Token", 10.0, 1500000.00, datetime.utcnow() - timedelta(days=15), "paid"),
                ("10% on Sale Agreement", 10.0, 1500000.00, datetime.utcnow() + timedelta(days=15), "pending"),
                ("20% on Plinth Level", 20.0, 3000000.00, datetime.utcnow() + timedelta(days=60), "pending"),
                ("30% on Structure & Slab", 30.0, 4500000.00, datetime.utcnow() + timedelta(days=120), "pending"),
                ("20% on Finishing & Flooring", 20.0, 3000000.00, datetime.utcnow() + timedelta(days=180), "pending"),
                ("10% on Handover & Possession", 10.0, 1500000.00, datetime.utcnow() + timedelta(days=240), "pending"),
            ]
            for name, pct, amt, due, st in milestones:
                ms = PaymentSchedule(
                    booking_id=booking.id,
                    milestone_name=name,
                    percentage=pct,
                    amount_due=amt,
                    amount_paid=amt if st == "paid" else 0.00,
                    due_date=due,
                    status=st
                )
                db.session.add(ms)
            db.session.commit()

    except Exception as e:
        db.session.rollback()

