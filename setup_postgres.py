import sys
import os
from datetime import datetime, timedelta
import uuid

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app import create_app
from app.extensions import db
from app.models import (
    Organization, User, Project, Building, Floor, InventoryUnit,
    Contact, SiteVisit, Deal, Negotiation, Booking, PaymentSchedule,
    ChannelPartner, Commission, Communication, Task, AIInsight, AuditLog, Activity
)

def seed_database():
    app = create_app()
    with app.app_context():
        print("Ensuring database schema is synchronized...")
        db.create_all()

        if Organization.query.first():
            print("Database already contains records. Skipping seed.")
            return

        print("Seeding Apex Real Estate OS enterprise dataset...")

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

        # 3. Channel Partners
        cp1 = ChannelPartner(
            organization_id=org.id,
            firm_name="Metro Realty Advisors",
            contact_person="Rajesh Singhania",
            email="rajesh@metroadvisors.com",
            phone="9840223344",
            rera_registration="TN/RERA/CP/2025/0812",
            tier="platinum",
            commission_rate_percent=3.00
        )
        cp2 = ChannelPartner(
            organization_id=org.id,
            firm_name="Urban Habitat Brokers",
            contact_person="Kavita Menon",
            email="kavita@urbanhabitat.in",
            phone="9840334455",
            rera_registration="TN/RERA/CP/2025/0934",
            tier="gold",
            commission_rate_percent=2.50
        )
        db.session.add_all([cp1, cp2])
        db.session.commit()

        # 4. Projects & Visual Tower Hierarchy
        p1 = Project(
            organization_id=org.id,
            name="Apex Horizon Towers",
            code="AHT",
            developer_name="Apex Living Group",
            location="Perungudi, OMR Expressway",
            city="Chennai",
            state="Tamil Nadu",
            postal_code="600096",
            rera_id="TN/RERA/2026/8912",
            status="under_construction",
            total_towers=2,
            total_units=24,
            min_price=8500000.00,
            max_price=22000000.00,
            possession_date=datetime(2027, 3, 31).date(),
            description="Luxury high-rise residential towers offering panoramic panoramic green views, biometric entry, infinity rooftop pool, and clubhouse.",
            amenities_json='["Clubhouse", "Infinity Pool", "Squash Court", "EV Charging", "Power Backup", "Gymnasium"]',
            banner_url="https://images.unsplash.com/photo-1545324418-cc1a3fa10c00?auto=format&fit=crop&w=1000&q=80"
        )

        p2 = Project(
            organization_id=org.id,
            name="Emerald Bay Waterfront",
            code="EBW",
            developer_name="Apex Living Group",
            location="Kovalam Beach Road, ECR",
            city="Chennai",
            state="Tamil Nadu",
            postal_code="603112",
            rera_id="TN/RERA/2026/9104",
            status="ready_to_move",
            total_towers=1,
            total_units=12,
            min_price=18000000.00,
            max_price=45000000.00,
            possession_date=datetime(2026, 9, 30).date(),
            description="Ultra-luxury beachfront gated community with private beach boardwalk, personal plunge pools, and 5-star concierge services.",
            amenities_json='["Private Beach Access", "Concierge", "Plunge Pools", "Helipad", "Yacht Club"]',
            banner_url="https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1000&q=80"
        )

        db.session.add_all([p1, p2])
        db.session.commit()

        # Add Towers, Floors, and Units for Apex Horizon Towers
        t1 = Building(project_id=p1.id, name="Tower Alpha", code="T-A", total_floors=5, units_per_floor=4)
        t2 = Building(project_id=p1.id, name="Tower Beta", code="T-B", total_floors=4, units_per_floor=4)
        t_ecr = Building(project_id=p2.id, name="Emerald Villa Block", code="VB-1", total_floors=3, units_per_floor=4)
        
        db.session.add_all([t1, t2, t_ecr])
        db.session.commit()

        # Seed Units for Tower Alpha
        facings = ['East', 'North', 'North-East', 'West']
        configs = ['2BHK', '3BHK', '3BHK', '4BHK']
        areas = [1250, 1650, 1780, 2400]
        base_prices = [8500000.00, 11500000.00, 12500000.00, 18500000.00]

        units_list = []
        for floor_num in range(1, 6):
            fl = Floor(building_id=t1.id, floor_number=floor_num, name=f"Floor {floor_num}")
            db.session.add(fl)
            db.session.flush()

            for u_idx in range(4):
                unit_no = f"A-{floor_num}0{u_idx+1}"
                # Set diverse statuses for rich visual grid
                st = 'available'
                if floor_num == 1 and u_idx == 0: st = 'booked'
                elif floor_num == 2 and u_idx == 1: st = 'hold'
                elif floor_num == 3 and u_idx == 2: st = 'sold'
                elif floor_num == 4 and u_idx == 3: st = 'blocked'

                unit = InventoryUnit(
                    organization_id=org.id,
                    project_id=p1.id,
                    building_id=t1.id,
                    floor_id=fl.id,
                    unit_number=unit_no,
                    unit_type=configs[u_idx],
                    bedrooms=2 if '2BHK' in configs[u_idx] else (3 if '3BHK' in configs[u_idx] else 4),
                    bathrooms=2.0 if '2BHK' in configs[u_idx] else 3.0,
                    carpet_area_sqft=areas[u_idx],
                    super_builtup_sqft=int(areas[u_idx] * 1.3),
                    facing=facings[u_idx],
                    base_price=base_prices[u_idx],
                    floor_rise_rate=float(floor_num * 25000),
                    premium_location_charge=100000.00 if facings[u_idx] in ['East', 'North-East'] else 0.00,
                    total_price=base_prices[u_idx] + (floor_num * 25000) + (100000.00 if facings[u_idx] in ['East', 'North-East'] else 0.00),
                    status=st
                )
                units_list.append(unit)

        # Seed Units for Emerald Bay
        for floor_num in range(1, 4):
            fl = Floor(building_id=t_ecr.id, floor_number=floor_num, name=f"Level {floor_num}")
            db.session.add(fl)
            db.session.flush()

            for u_idx in range(4):
                unit_no = f"EB-{floor_num}0{u_idx+1}"
                st = 'available'
                if floor_num == 1 and u_idx == 0: st = 'booked'
                elif floor_num == 2 and u_idx == 0: st = 'hold'

                unit = InventoryUnit(
                    organization_id=org.id,
                    project_id=p2.id,
                    building_id=t_ecr.id,
                    floor_id=fl.id,
                    unit_number=unit_no,
                    unit_type="Penthouse" if floor_num == 3 else "3BHK",
                    bedrooms=4 if floor_num == 3 else 3,
                    bathrooms=4.0 if floor_num == 3 else 3.0,
                    carpet_area_sqft=2800 if floor_num == 3 else 2100,
                    super_builtup_sqft=3500 if floor_num == 3 else 2600,
                    facing='East',
                    base_price=35000000.00 if floor_num == 3 else 22000000.00,
                    total_price=35000000.00 if floor_num == 3 else 22000000.00,
                    status=st
                )
                units_list.append(unit)

        db.session.add_all(units_list)
        db.session.commit()

        # 5. Contacts / Customer 360 Leads
        now = datetime.utcnow()
        c1 = Contact(
            organization_id=org.id,
            first_name="Rohan",
            last_name="Sundaram",
            email="rohan.s@tcs.com",
            phone="9840119900",
            whatsapp_number="9840119900",
            city="Chennai",
            contact_type="buyer",
            source="meta_ads",
            lifecycle_stage="site_visit_completed",
            temperature="hot",
            owner_agent_id=exec1.id,
            preferred_project_id=p1.id,
            budget_min=11000000.00,
            budget_max=13500000.00,
            preferred_configurations="3BHK",
            preferred_facing="East",
            purchase_timeline="immediate",
            lead_score=92,
            lead_health=88,
            ai_priority_score=94,
            last_contacted_at=now - timedelta(hours=36),
            next_follow_up_at=now + timedelta(hours=4),
            notes="Completed site visit for Unit A-202. Very impressed with clubhouse; requesting final cost sheet with zero floor rise."
        )

        c2 = Contact(
            organization_id=org.id,
            first_name="Ananya",
            last_name="Krishnan",
            email="ananya.k@biotech.org",
            phone="9840228811",
            whatsapp_number="9840228811",
            city="Bengaluru",
            contact_type="buyer",
            source="website",
            lifecycle_stage="negotiation",
            temperature="hot",
            owner_agent_id=manager.id,
            preferred_project_id=p1.id,
            budget_min=12000000.00,
            budget_max=13000000.00,
            preferred_configurations="3BHK",
            preferred_facing="North",
            purchase_timeline="1_month",
            lead_score=95,
            lead_health=90,
            ai_priority_score=96,
            last_contacted_at=now - timedelta(hours=18),
            next_follow_up_at=now + timedelta(hours=2),
            notes="Active in Deal Room for Unit A-303. Requested 6% festival discount; waiting for manager sign-off."
        )

        c3 = Contact(
            organization_id=org.id,
            first_name="Deepak",
            last_name="Chawla",
            email="deepak.c@ventures.io",
            phone="9840337722",
            city="Chennai",
            contact_type="investor",
            source="channel_partner",
            channel_partner_id=cp1.id,
            lifecycle_stage="booking",
            temperature="hot",
            owner_agent_id=exec1.id,
            preferred_project_id=p2.id,
            budget_min=20000000.00,
            budget_max=25000000.00,
            preferred_configurations="3BHK",
            preferred_facing="East",
            purchase_timeline="immediate",
            lead_score=98,
            lead_health=96,
            ai_priority_score=90,
            last_contacted_at=now - timedelta(hours=6),
            notes="Confirmed booking for Emerald Bay Unit EB-101. Token of ₹1,00,000 cleared."
        )

        c4 = Contact(
            organization_id=org.id,
            first_name="Siddharth",
            last_name="Nambiar",
            email="siddharth.n@fintech.co",
            phone="9840446633",
            city="Chennai",
            contact_type="buyer",
            source="google_ads",
            lifecycle_stage="qualified",
            temperature="warm",
            owner_agent_id=exec2.id,
            preferred_project_id=p1.id,
            budget_min=8000000.00,
            budget_max=9500000.00,
            preferred_configurations="2BHK",
            preferred_facing="North-East",
            purchase_timeline="3_months",
            lead_score=75,
            lead_health=78,
            ai_priority_score=76,
            last_contacted_at=now - timedelta(days=2),
            next_follow_up_at=now + timedelta(days=1),
            notes="Looking for a 2BHK on higher floors with morning sunlight."
        )

        db.session.add_all([c1, c2, c3, c4])
        db.session.commit()

        # 6. Site Visits
        sv1 = SiteVisit(
            organization_id=org.id,
            contact_id=c1.id,
            project_id=p1.id,
            unit_id=units_list[5].id, # A-202
            salesperson_id=exec1.id,
            scheduled_at=now - timedelta(days=2),
            completed_at=now - timedelta(days=2),
            status="completed",
            interest_level=4,
            budget_reaction="negotiable",
            objections="Price / Budget",
            preferred_unit_number="A-202",
            next_action="Send revised milestone plan and lock unit token",
            feedback_notes="Client attended with spouse. Loved the master bedroom view and corner ventilation."
        )

        sv2 = SiteVisit(
            organization_id=org.id,
            contact_id=c4.id,
            project_id=p1.id,
            salesperson_id=exec2.id,
            scheduled_at=now + timedelta(days=2, hours=3),
            status="scheduled",
            pickup_required=True,
            pickup_location="Adyar, Near Gandhinagar Club"
        )

        db.session.add_all([sv1, sv2])
        db.session.commit()

        # 7. Deals & Negotiations
        deal1 = Deal(
            organization_id=org.id,
            title="Rohan Sundaram — 3BHK Unit A-202",
            contact_id=c1.id,
            project_id=p1.id,
            unit_id=units_list[5].id,
            salesperson_id=exec1.id,
            stage="negotiation",
            deal_value=12400000.00,
            probability_percent=80,
            health_score=88,
            risk_level="low"
        )

        deal2 = Deal(
            organization_id=org.id,
            title="Ananya Krishnan — 3BHK Unit A-303",
            contact_id=c2.id,
            project_id=p1.id,
            unit_id=units_list[10].id,
            salesperson_id=manager.id,
            stage="negotiation",
            deal_value=12200000.00,
            probability_percent=85,
            health_score=92,
            risk_level="low"
        )

        deal3 = Deal(
            organization_id=org.id,
            title="Deepak Chawla — Emerald Bay EB-101",
            contact_id=c3.id,
            project_id=p2.id,
            unit_id=units_list[20].id,
            salesperson_id=exec1.id,
            stage="booking",
            deal_value=22000000.00,
            probability_percent=95,
            health_score=96,
            risk_level="low"
        )

        db.session.add_all([deal1, deal2, deal3])
        db.session.commit()

        # Negotiation with Anomaly check on deal2
        neg2 = Negotiation(
            deal_id=deal2.id,
            unit_id=units_list[10].id,
            contact_id=c2.id,
            salesperson_id=manager.id,
            original_price=12800000.00,
            quoted_price=12800000.00,
            discount_amount=600000.00,
            discount_percent=4.69,
            offer_price=12200000.00,
            discount_status="pending_manager",
            is_anomaly=False,
            anomaly_reason="Manager approval required for 4.7% commercial discount."
        )
        db.session.add(neg2)
        db.session.commit()

        # 8. Booking & CLP Milestone Schedules
        bk = Booking(
            organization_id=org.id,
            deal_id=deal3.id,
            unit_id=units_list[20].id,
            contact_id=c3.id,
            salesperson_id=exec1.id,
            channel_partner_id=cp1.id,
            booking_number="BK-2026-0891",
            booking_date=(now - timedelta(days=5)).date(),
            total_agreement_value=22000000.00,
            booking_token_amount=100000.00,
            status="confirmed",
            payment_plan_name="Construction Linked Plan (CLP)"
        )
        db.session.add(bk)
        db.session.flush()

        # CLP Milestones
        now_d = now.date()
        m_list = [
            ("Booking Token (Received)", now_d - timedelta(days=5), 100000.00, 100000.00, "received", "RCP-889901"),
            ("10% Agreement Signing", now_d + timedelta(days=15), 2100000.00, 0.00, "upcoming", None),
            ("Plinth Level Completion (20%)", now_d + timedelta(days=90), 4400000.00, 0.00, "pending", None),
            ("Structure / 5th Slab (20%)", now_d + timedelta(days=180), 4400000.00, 0.00, "pending", None),
            ("Finishing & Brickwork (25%)", now_d + timedelta(days=270), 5500000.00, 0.00, "pending", None),
            ("Possession & Key Handover (25%)", now_d + timedelta(days=365), 5500000.00, 0.00, "pending", None),
        ]
        for name, due_d, amt, paid_amt, stat, rcp in m_list:
            ps = PaymentSchedule(
                booking_id=bk.id,
                milestone_name=name,
                due_date=due_d,
                amount=amt,
                paid_amount=paid_amt,
                status=stat,
                receipt_number=rcp,
                payment_date=(now_d - timedelta(days=5)) if paid_amt > 0 else None,
                payment_method="bank_transfer" if paid_amt > 0 else None
            )
            db.session.add(ps)

        # 9. Channel Partner Commission for CP1
        comm1 = Commission(
            channel_partner_id=cp1.id,
            booking_id=bk.id,
            agreement_value=22000000.00,
            commission_rate=3.00,
            commission_amount=660000.00,
            status="approved"
        )
        db.session.add(comm1)

        # 10. Initial Activities & Timeline
        act1 = Activity(
            contact_id=c1.id,
            agent_id=exec1.id,
            type="showing",
            title="Site Visit Completed for Unit A-202",
            notes="Walked through 3BHK model flat. Client requested zero floor-rise discount."
        )
        act2 = Activity(
            contact_id=c2.id,
            agent_id=manager.id,
            type="call",
            title="Deal Room Negotiation Call",
            notes="Discussed ₹6L discount and 6-stage CLP payment schedule."
        )
        db.session.add_all([act1, act2])

        # 11. Initial Audit Logs
        log1 = AuditLog(
            organization_id=org.id,
            user_id=admin.id,
            action="init_system",
            entity_type="Organization",
            entity_id=org.id,
            description="System initialized with Apex Real Estate living tenant and inventory."
        )
        db.session.add(log1)

        db.session.commit()
        print("Database seeded successfully with enterprise real estate dataset!")
        print("\nDEMO CREDENTIALS:")
        print("   Super Admin:     admin@apex.com   / AdminPass123!")
        print("   Sales Manager:   marcus@apex.com  / AgentPass123!")
        print("   Sales Executive: priya@apex.com   / SalesPass123!")
        print("   Finance Lead:    finance@apex.com / FinancePass123!\n")

if __name__ == '__main__':
    seed_database()
