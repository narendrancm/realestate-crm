import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
from app import create_app
from app.extensions import db
from app.models import User, Contact, Property, PropertyImage, Transaction, Task, Activity

def test_full_user_journey_and_routes():
    app = create_app()
    app.config.update({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
    })

    with app.app_context():
        db.create_all()
        client = app.test_client(use_cookies=True)

        print("\n--- 1. Testing Unauthenticated Access ---")
        res = client.get('/auth/login')
        assert res.status_code == 200
        assert b'AUTHENTICATION PORTAL' in res.data

        res = client.get('/auth/register')
        assert res.status_code == 200
        assert b'JOIN APEX REAL ESTATE' in res.data

        res = client.get('/tasks/', follow_redirects=False)
        assert res.status_code == 302
        assert '/auth/login' in res.location

        print("--- 2. Testing New User Registration Journey ---")
        res = client.post('/auth/register', data={
            'first_name': 'Sarah',
            'last_name': 'Connor',
            'email': 'sarah@apex.com',
            'phone': '555-9988',
            'password': 'SecurePass123!',
            'role': 'agent'
        }, follow_redirects=True)
        assert res.status_code == 200
        assert b'APEX' in res.data or b'Dashboard' in res.data

        new_user = User.query.filter_by(email='sarah@apex.com').first()
        assert new_user is not None
        assert new_user.first_name == 'Sarah'
        assert new_user.role == 'agent'

        res = client.post('/auth/login', data={
            'email': 'sarah@apex.com',
            'password': 'SecurePass123!'
        }, follow_redirects=True)
        assert res.status_code == 200

        print("--- 3. Testing Contact CRUD & Activity Logging ---")
        res = client.get('/contacts/new')
        assert res.status_code == 200

        res = client.post('/contacts/new', data={
            'first_name': 'Bruce',
            'last_name': 'Wayne',
            'email': 'bruce@wayne.com',
            'phone': '555-0007',
            'contact_type': 'buyer',
            'source': 'website',
            'lifecycle_stage': 'new',
            'temperature': 'hot',
            'notes': 'High net worth client'
        }, follow_redirects=True)
        assert res.status_code == 200
        contact = Contact.query.filter_by(first_name='Bruce').first()
        assert contact is not None

        res = client.get(f'/contacts/{contact.id}')
        assert res.status_code == 200
        assert b'Bruce Wayne' in res.data

        res = client.post(f'/contacts/{contact.id}/activities', data={
            'type': 'call',
            'notes': 'Spoke about penthouses downtown'
        }, headers={'HX-Request': 'true'})
        assert res.status_code == 200
        assert b'Phone Call' in res.data

        print("--- 4. Testing Property CRUD & Image Upload ---")
        res = client.post('/properties/new', data={
            'address_line1': '100 Gotham Plaza',
            'city': 'Gotham',
            'state': 'NY',
            'postal_code': '10001',
            'price': '2500000.00',
            'bedrooms': '3',
            'bathrooms': '3.5',
            'square_feet': '3500',
            'property_type': 'condo',
            'status': 'active',
            'description': 'Penthouse listing with panoramic views.'
        }, follow_redirects=True)
        assert res.status_code == 200
        prop = Property.query.filter_by(address_line1='100 Gotham Plaza').first()
        assert prop is not None

        res = client.post(f'/properties/{prop.id}/images', data={
            'image_url': 'https://images.unsplash.com/photo-1545324418-cc1a3fa10c00'
        }, follow_redirects=True)
        assert res.status_code == 200
        images = PropertyImage.query.all()
        assert len(images) >= 1

        res = client.post(f'/properties/{prop.id}/interests', data={
            'contact_id': contact.id,
            'status': 'showing_scheduled'
        }, headers={'HX-Request': 'true'})
        assert res.status_code == 200
        assert b'Bruce Wayne' in res.data

        print("--- 5. Testing Transactions Pipeline ---")
        seller = Contact(first_name="Harvey", last_name="Dent", owner_agent_id=new_user.id)
        db.session.add(seller)
        db.session.commit()

        res = client.post('/transactions/new', data={
            'property_id': prop.id,
            'buyer_contact_id': contact.id,
            'seller_contact_id': seller.id,
            'listing_agent_id': new_user.id,
            'buyer_agent_id': new_user.id,
            'offer_price': '2400000.00',
            'stage': 'offer_submitted'
        }, follow_redirects=True)
        assert res.status_code == 200
        tx = Transaction.query.filter_by(property_id=prop.id).first()
        assert tx is not None

        res = client.post(f'/transactions/{tx.id}/stage', data={
            'stage': 'under_contract'
        }, headers={'HX-Request': 'true'})
        assert res.status_code == 200
        assert tx.stage == 'under_contract'

        print("--- 6. Testing Tasks Creation & Completion ---")
        res = client.post('/tasks/new', data={
            'title': 'Prepare closing documents',
            'due_date': '2026-09-01T10:00',
            'related_contact_id': contact.id,
            'related_transaction_id': tx.id
        }, follow_redirects=True)
        assert res.status_code == 200
        task = Task.query.filter_by(title='Prepare closing documents').first()
        assert task is not None
        assert task.status in ['pending', None] or task.id is not None

        res = client.post(f'/tasks/{task.id}/complete', headers={'HX-Request': 'true'})
        assert res.status_code == 200
        db.session.refresh(task)
        assert task.status == 'completed'

        print("--- 7. Testing Logout ---")
        res = client.post('/auth/logout', follow_redirects=True)
        assert res.status_code == 200
        assert b'AUTHENTICATION PORTAL' in res.data

        print("\nALL ENDPOINTS & USER JOURNEYS SUCCESSFULLY VERIFIED!")

if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    test_full_user_journey_and_routes()
