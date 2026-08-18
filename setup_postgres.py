import sys
import os
from datetime import datetime, timedelta

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from app import create_app
from app.extensions import db
from app.models import User, Contact, Activity, Property, PropertyImage, PropertyInterest, Transaction, Task

def seed_database():
    app = create_app()
    with app.app_context():
        print("Initializing database schema...")
        db.create_all()

        if User.query.filter_by(email='admin@apex.com').first():
            print("Database already seeded! Existing admin found.")
            return

        print("Seeding initial accounts and real estate CRM records...")

        admin = User(
            first_name="Alexandra",
            last_name="Vance",
            email="admin@apex.com",
            role="admin",
            phone="555-0100"
        )
        admin.set_password("AdminPass123!")

        agent = User(
            first_name="Marcus",
            last_name="Sterling",
            email="marcus@apex.com",
            role="agent",
            phone="555-0199"
        )
        agent.set_password("AgentPass123!")

        db.session.add_all([admin, agent])
        db.session.commit()

        c1 = Contact(
            first_name="Eleanor",
            last_name="Pryce",
            email="eleanor.p@gmail.com",
            phone="555-0123",
            contact_type="buyer",
            source="website",
            lifecycle_stage="qualified",
            temperature="hot",
            owner_agent_id=agent.id,
            notes="Looking for a 3-bed single family home under $900k."
        )

        c2 = Contact(
            first_name="Julian",
            last_name="Thorne",
            email="julian.t@techcorp.io",
            phone="555-0144",
            contact_type="seller",
            source="referral",
            lifecycle_stage="client",
            temperature="warm",
            owner_agent_id=admin.id,
            notes="Selling luxury condo downtown."
        )

        db.session.add_all([c1, c2])
        db.session.commit()

        p1 = Property(
            address_line1="742 Evergreen Terrace",
            city="Springfield",
            state="IL",
            postal_code="62704",
            price=680000.00,
            bedrooms=4,
            bathrooms=2.5,
            square_feet=2800,
            property_type="single_family",
            status="active",
            listing_agent_id=agent.id,
            seller_contact_id=c2.id,
            description="Beautiful modern single family home with updated kitchen and spacious backyard."
        )

        p2 = Property(
            address_line1="100 Grand Avenue, Unit 14B",
            city="Metropolis",
            state="NY",
            postal_code="10001",
            price=1250000.00,
            bedrooms=2,
            bathrooms=2.0,
            square_feet=1500,
            property_type="condo",
            status="under_contract",
            listing_agent_id=admin.id,
            seller_contact_id=c2.id,
            description="Luxury high-rise condo with skyline views and full concierge amenities."
        )

        db.session.add_all([p1, p2])
        db.session.commit()

        img1 = PropertyImage(
            property_id=p1.id,
            url="https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1000&q=80",
            is_primary=True
        )
        img2 = PropertyImage(
            property_id=p2.id,
            url="https://images.unsplash.com/photo-1545324418-cc1a3fa10c00?auto=format&fit=crop&w=1000&q=80",
            is_primary=True
        )
        db.session.add_all([img1, img2])

        interest = PropertyInterest(
            contact_id=c1.id,
            property_id=p1.id,
            status="showing_scheduled",
            scheduled_at=datetime.utcnow() + timedelta(days=2),
            feedback="Requested evening viewing."
        )
        db.session.add(interest)

        act = Activity(
            contact_id=c1.id,
            agent_id=agent.id,
            type="call",
            notes="Discussed budget parameters and scheduled showing for 742 Evergreen Terrace."
        )
        db.session.add(act)

        tx = Transaction(
            property_id=p2.id,
            buyer_contact_id=c1.id,
            seller_contact_id=c2.id,
            listing_agent_id=admin.id,
            buyer_agent_id=agent.id,
            stage="under_contract",
            offer_price=1200000.00,
            commission_rate=2.5
        )
        db.session.add(tx)

        t1 = Task(
            title="Conduct appraisal inspection for 100 Grand Ave",
            due_date=datetime.utcnow() + timedelta(hours=5),
            status="pending",
            assigned_to_agent_id=agent.id,
            related_property_id=p2.id,
            related_transaction_id=tx.id
        )

        t2 = Task(
            title="Follow up with Eleanor regarding mortgage pre-approval letter",
            due_date=datetime.utcnow() + timedelta(days=3),
            status="pending",
            assigned_to_agent_id=agent.id,
            related_contact_id=c1.id
        )
        db.session.add_all([t1, t2])

        db.session.commit()
        print("Database successfully seeded!")
        print("\nDEMO CREDENTIALS:")
        print("   Admin Account: admin@apex.com / AdminPass123!")
        print("   Agent Account: marcus@apex.com / AgentPass123!\n")

if __name__ == '__main__':
    seed_database()
