import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from app import create_app
from app.extensions import db
from app.models import User, Contact, Property, Transaction, Task, Activity

@pytest.fixture
def app():
    app = create_app()
    app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
    })

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def test_user_authentication(app):
    with app.app_context():
        u = User(first_name="Test", last_name="Agent", email="agent@test.com", role="agent")
        u.set_password("Secret123")
        db.session.add(u)
        db.session.commit()

        user = User.query.filter_by(email="agent@test.com").first()
        assert user is not None
        assert user.check_password("Secret123") is True
        assert user.check_password("WrongPassword") is False

def test_transaction_foreign_keys_ambiguity(app):
    with app.app_context():
        agent1 = User(first_name="Listing", last_name="Agent", email="list@test.com")
        agent1.set_password("pass")
        agent2 = User(first_name="Buyer", last_name="Agent", email="buyagent@test.com")
        agent2.set_password("pass")

        c1 = Contact(first_name="Buyer", last_name="Client", owner_agent=agent2)
        c2 = Contact(first_name="Seller", last_name="Client", owner_agent=agent1)

        p = Property(address_line1="123 Main St", city="City", state="ST", postal_code="00000", price=500000, listing_agent=agent1)
        db.session.add_all([agent1, agent2, c1, c2, p])
        db.session.commit()

        tx = Transaction(
            property_id=p.id,
            buyer_contact_id=c1.id,
            seller_contact_id=c2.id,
            listing_agent_id=agent1.id,
            buyer_agent_id=agent2.id,
            stage="offer_submitted"
        )
        db.session.add(tx)
        db.session.commit()

        retrieved_tx = db.session.get(Transaction, tx.id)
        assert retrieved_tx.buyer_contact.first_name == "Buyer"
        assert retrieved_tx.seller_contact.first_name == "Seller"
        assert retrieved_tx.listing_agent.email == "list@test.com"
        assert retrieved_tx.buyer_agent.email == "buyagent@test.com"

def test_task_nullable_fk_contexts(app):
    with app.app_context():
        u = User(first_name="Agent", last_name="User", email="taskagent@test.com")
        u.set_password("pass")
        db.session.add(u)
        db.session.commit()

        t1 = Task(title="General task", assigned_to_agent_id=u.id)
        db.session.add(t1)
        db.session.commit()

        assert t1.id is not None
        assert t1.related_contact_id is None
        assert t1.related_property_id is None
        assert t1.related_transaction_id is None
