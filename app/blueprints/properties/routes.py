import os
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models.property import Property
from app.models.property_image import PropertyImage
from app.models.property_interest import PropertyInterest
from app.models.contact import Contact
from app.models.user import User

properties_bp = Blueprint('properties', __name__)

def get_scoped_properties_query():
    query = Property.query
    if current_user.role == 'agent':
        query = query.filter(Property.listing_agent_id == current_user.id)
    return query

@properties_bp.route('/', methods=['GET'])
@login_required
def list_properties():
    query = get_scoped_properties_query()

    status_filter = request.args.get('status')
    type_filter = request.args.get('property_type')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    search_q = request.args.get('q', '').strip()

    if status_filter:
        query = query.filter(Property.status == status_filter)
    if type_filter:
        query = query.filter(Property.property_type == type_filter)
    if min_price is not None:
        query = query.filter(Property.price >= min_price)
    if max_price is not None:
        query = query.filter(Property.price <= max_price)
    if search_q:
        search_pattern = f"%{search_q}%"
        query = query.filter(
            (Property.address_line1.ilike(search_pattern)) |
            (Property.city.ilike(search_pattern)) |
            (Property.state.ilike(search_pattern))
        )

    properties = query.order_by(Property.created_at.desc()).all()

    if request.headers.get('HX-Request'):
        return render_template('properties/_property_cards.html', properties=properties)

    return render_template('properties/list.html', properties=properties)

@properties_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create_property():
    if request.method == 'POST':
        address_line1 = request.form.get('address_line1', '').strip()
        city = request.form.get('city', '').strip()
        state = request.form.get('state', '').strip()
        postal_code = request.form.get('postal_code', '').strip()
        price = request.form.get('price', type=float)
        bedrooms = request.form.get('bedrooms', type=int)
        bathrooms = request.form.get('bathrooms', type=float)
        square_feet = request.form.get('square_feet', type=int)
        property_type = request.form.get('property_type')
        status = request.form.get('status', 'active')
        seller_contact_id = request.form.get('seller_contact_id', type=int) or None
        description = request.form.get('description', '').strip() or None

        listing_agent_id = request.form.get('listing_agent_id', type=int) or current_user.id
        if current_user.role == 'agent':
            listing_agent_id = current_user.id

        if not address_line1 or not city or not state or not postal_code or price is None:
            flash('Address details and price are required.', 'error')
            return render_template('properties/form.html', property=None)

        prop = Property(
            address_line1=address_line1,
            city=city,
            state=state,
            postal_code=postal_code,
            price=price,
            bedrooms=bedrooms,
            bathrooms=bathrooms,
            square_feet=square_feet,
            property_type=property_type,
            status=status,
            listing_agent_id=listing_agent_id,
            seller_contact_id=seller_contact_id,
            description=description
        )

        db.session.add(prop)
        db.session.commit()
        flash('Property listing created successfully.', 'success')
        return redirect(url_for('properties.view_property', id=prop.id))

    agents = User.query.filter_by(is_active=True).all() if current_user.role != 'agent' else []
    contacts = Contact.query.all()
    return render_template('properties/form.html', property=None, agents=agents, contacts=contacts)

@properties_bp.route('/<int:id>', methods=['GET'])
@login_required
def view_property(id):
    prop = get_scoped_properties_query().filter_by(id=id).first_or_404()
    interests = PropertyInterest.query.filter_by(property_id=prop.id).all()
    available_contacts = Contact.query.all()
    return render_template('properties/detail.html', property=prop, interests=interests, available_contacts=available_contacts)

@properties_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_property(id):
    prop = get_scoped_properties_query().filter_by(id=id).first_or_404()

    if request.method == 'POST':
        prop.address_line1 = request.form.get('address_line1', '').strip()
        prop.city = request.form.get('city', '').strip()
        prop.state = request.form.get('state', '').strip()
        prop.postal_code = request.form.get('postal_code', '').strip()
        prop.price = request.form.get('price', type=float)
        prop.bedrooms = request.form.get('bedrooms', type=int)
        prop.bathrooms = request.form.get('bathrooms', type=float)
        prop.square_feet = request.form.get('square_feet', type=int)
        prop.property_type = request.form.get('property_type')
        prop.status = request.form.get('status')
        prop.seller_contact_id = request.form.get('seller_contact_id', type=int) or None
        prop.description = request.form.get('description', '').strip() or None

        if current_user.role != 'agent' and request.form.get('listing_agent_id'):
            prop.listing_agent_id = int(request.form.get('listing_agent_id'))

        db.session.commit()
        flash('Property listing updated successfully.', 'success')
        return redirect(url_for('properties.view_property', id=prop.id))

    agents = User.query.filter_by(is_active=True).all() if current_user.role != 'agent' else []
    contacts = Contact.query.all()
    return render_template('properties/form.html', property=prop, agents=agents, contacts=contacts)

@properties_bp.route('/<int:id>/images', methods=['POST'])
@login_required
def upload_image(id):
    prop = get_scoped_properties_query().filter_by(id=id).first_or_404()
    
    image_url = request.form.get('image_url', '').strip()
    if image_url:
        is_primary = True if len(prop.images) == 0 else False
        img = PropertyImage(property_id=prop.id, url=image_url, is_primary=is_primary)
        db.session.add(img)
        db.session.commit()
        flash('Property image added successfully.', 'success')

    return redirect(url_for('properties.view_property', id=prop.id))

@properties_bp.route('/<int:id>/interests', methods=['POST'])
@login_required
def add_interest(id):
    prop = get_scoped_properties_query().filter_by(id=id).first_or_404()
    contact_id = request.form.get('contact_id', type=int)
    status = request.form.get('status', 'interested')

    if contact_id:
        existing = PropertyInterest.query.filter_by(contact_id=contact_id, property_id=prop.id).first()
        if not existing:
            interest = PropertyInterest(
                contact_id=contact_id,
                property_id=prop.id,
                status=status
            )
            db.session.add(interest)
            db.session.commit()
            flash('Contact linked to property interest.', 'success')
        else:
            existing.status = status
            db.session.commit()
            flash('Interest status updated.', 'info')

    interests = PropertyInterest.query.filter_by(property_id=prop.id).all()
    if request.headers.get('HX-Request'):
        return render_template('properties/_interest_list.html', interests=interests, property=prop)

    return redirect(url_for('properties.view_property', id=prop.id))
