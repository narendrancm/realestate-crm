from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models.contact import Contact
from app.models.activity import Activity
from app.models.user import User
from app.models.property import Property
from app.models.property_interest import PropertyInterest

contacts_bp = Blueprint('contacts', __name__)

def get_scoped_contacts_query():
    query = Contact.query
    if current_user.role == 'agent':
        query = query.filter(Contact.owner_agent_id == current_user.id)
    return query

@contacts_bp.route('/', methods=['GET'])
@login_required
def list_contacts():
    query = get_scoped_contacts_query()

    stage_filter = request.args.get('lifecycle_stage')
    temp_filter = request.args.get('temperature')
    owner_filter = request.args.get('owner_agent_id')
    search_q = request.args.get('q', '').strip()

    if stage_filter:
        query = query.filter(Contact.lifecycle_stage == stage_filter)
    if temp_filter:
        query = query.filter(Contact.temperature == temp_filter)
    if owner_filter and current_user.role != 'agent':
        query = query.filter(Contact.owner_agent_id == int(owner_filter))
    if search_q:
        search_pattern = f"%{search_q}%"
        query = query.filter(
            (Contact.first_name.ilike(search_pattern)) |
            (Contact.last_name.ilike(search_pattern)) |
            (Contact.email.ilike(search_pattern)) |
            (Contact.phone.ilike(search_pattern))
        )

    contacts = query.order_by(Contact.updated_at.desc()).all()
    agents = User.query.filter_by(is_active=True).all() if current_user.role != 'agent' else []

    if request.headers.get('HX-Request'):
        return render_template('contacts/_contact_table.html', contacts=contacts)

    return render_template('contacts/list.html', contacts=contacts, agents=agents)

@contacts_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create_contact():
    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip() or None
        phone = request.form.get('phone', '').strip() or None
        contact_type = request.form.get('contact_type')
        source = request.form.get('source')
        lifecycle_stage = request.form.get('lifecycle_stage', 'new')
        temperature = request.form.get('temperature', 'warm')
        notes = request.form.get('notes', '').strip() or None
        owner_agent_id = request.form.get('owner_agent_id', type=int) or current_user.id

        if current_user.role == 'agent':
            owner_agent_id = current_user.id

        if not first_name or not last_name:
            flash('First name and Last name are required.', 'error')
            return render_template('contacts/form.html', contact=None)

        contact = Contact(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            contact_type=contact_type,
            source=source,
            lifecycle_stage=lifecycle_stage,
            temperature=temperature,
            notes=notes,
            owner_agent_id=owner_agent_id
        )

        db.session.add(contact)
        db.session.commit()
        flash(f'Contact {contact.full_name} created successfully.', 'success')
        return redirect(url_for('contacts.view_contact', id=contact.id))

    agents = User.query.filter_by(is_active=True).all() if current_user.role != 'agent' else []
    return render_template('contacts/form.html', contact=None, agents=agents)

@contacts_bp.route('/<int:id>', methods=['GET'])
@login_required
def view_contact(id):
    contact = get_scoped_contacts_query().filter_by(id=id).first_or_404()
    activities = Activity.query.filter_by(contact_id=contact.id).order_by(Activity.occurred_at.desc()).all()
    interests = PropertyInterest.query.filter_by(contact_id=contact.id).all()
    available_properties = Property.query.filter_by(status='active').all()

    return render_template('contacts/detail.html', contact=contact, activities=activities, interests=interests, available_properties=available_properties)

@contacts_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_contact(id):
    contact = get_scoped_contacts_query().filter_by(id=id).first_or_404()

    if request.method == 'POST':
        contact.first_name = request.form.get('first_name', '').strip()
        contact.last_name = request.form.get('last_name', '').strip()
        contact.email = request.form.get('email', '').strip() or None
        contact.phone = request.form.get('phone', '').strip() or None
        contact.contact_type = request.form.get('contact_type')
        contact.source = request.form.get('source')
        contact.lifecycle_stage = request.form.get('lifecycle_stage')
        contact.temperature = request.form.get('temperature')
        contact.notes = request.form.get('notes', '').strip() or None

        if current_user.role != 'agent' and request.form.get('owner_agent_id'):
            contact.owner_agent_id = int(request.form.get('owner_agent_id'))

        db.session.commit()
        flash('Contact details updated successfully.', 'success')
        return redirect(url_for('contacts.view_contact', id=contact.id))

    agents = User.query.filter_by(is_active=True).all() if current_user.role != 'agent' else []
    return render_template('contacts/form.html', contact=contact, agents=agents)

@contacts_bp.route('/<int:id>/activities', methods=['POST'])
@login_required
def log_activity(id):
    contact = get_scoped_contacts_query().filter_by(id=id).first_or_404()
    activity_type = request.form.get('type')
    notes = request.form.get('notes', '').strip()

    if activity_type:
        activity = Activity(
            contact_id=contact.id,
            agent_id=current_user.id,
            type=activity_type,
            notes=notes,
            occurred_at=datetime.utcnow()
        )
        contact.last_contacted_at = datetime.utcnow()
        db.session.add(activity)
        db.session.commit()

    activities = Activity.query.filter_by(contact_id=contact.id).order_by(Activity.occurred_at.desc()).all()
    
    if request.headers.get('HX-Request'):
        return render_template('contacts/_activity_timeline.html', activities=activities, contact=contact)

    return redirect(url_for('contacts.view_contact', id=contact.id))
