from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Contact, Project, InventoryUnit, Activity, Communication, SiteVisit, Deal, Task, User, LIFECYCLE_STAGES, TEMPERATURES, SOURCES, CONTACT_TYPES
from app.services.auth_guard import get_tenant_query, log_audit
from app.services.ai import parse_unstructured_enquiry, match_customer_with_inventory, compute_lead_priority_score

leads_bp = Blueprint('leads', __name__)

@leads_bp.route('/', methods=['GET'])
@login_required
def list_leads():
    query = get_tenant_query(Contact)

    if current_user.role in ['sales_executive', 'telecaller']:
        query = query.filter(Contact.owner_agent_id == current_user.id)

    # Filters
    stage_filter = request.args.get('lifecycle_stage')
    temp_filter = request.args.get('temperature')
    source_filter = request.args.get('source')
    project_filter = request.args.get('project_id', type=int)
    agent_filter = request.args.get('owner_agent_id', type=int)
    search_q = request.args.get('q', '').strip()
    view_mode = request.args.get('view', 'table') # table, kanban, list

    if stage_filter:
        query = query.filter(Contact.lifecycle_stage == stage_filter)
    if temp_filter:
        query = query.filter(Contact.temperature == temp_filter)
    if source_filter:
        query = query.filter(Contact.source == source_filter)
    if project_filter:
        query = query.filter(Contact.preferred_project_id == project_filter)
    if agent_filter and current_user.is_admin_or_manager:
        query = query.filter(Contact.owner_agent_id == agent_filter)
    if search_q:
        search_pattern = f"%{search_q}%"
        query = query.filter(
            (Contact.first_name.ilike(search_pattern)) |
            (Contact.last_name.ilike(search_pattern)) |
            (Contact.email.ilike(search_pattern)) |
            (Contact.phone.ilike(search_pattern)) |
            (Contact.city.ilike(search_pattern))
        )

    contacts = query.order_by(Contact.updated_at.desc()).all()
    projects = get_tenant_query(Project).all()
    agents = get_tenant_query(User).filter_by(is_active=True).all()

    # If Kanban view mode, group contacts by lifecycle stage
    kanban_stages = {}
    if view_mode == 'kanban':
        for stage in LIFECYCLE_STAGES:
            kanban_stages[stage] = [c for c in contacts if c.lifecycle_stage == stage]

    if request.headers.get('HX-Request'):
        if view_mode == 'kanban':
            return render_template('leads/_kanban_view.html', kanban_stages=kanban_stages, stages=LIFECYCLE_STAGES)
        return render_template('leads/_leads_table.html', contacts=contacts)

    return render_template(
        'leads/list.html',
        contacts=contacts,
        projects=projects,
        agents=agents,
        stages=LIFECYCLE_STAGES,
        temperatures=TEMPERATURES,
        sources=SOURCES,
        view_mode=view_mode,
        kanban_stages=kanban_stages
    )

@leads_bp.route('/parse-enquiry', methods=['POST'])
@login_required
def parse_enquiry():
    """
    Zero-Data-Entry Endpoint:
    Parses unformatted incoming message (WhatsApp text, email body, voice transcription)
    and returns structured JSON with entities extracted.
    """
    raw_payload = request.get_json(silent=True) or {}
    text = request.form.get('raw_text', '') or request.form.get('message', '') or raw_payload.get('raw_text', '') or raw_payload.get('message', '')
    extracted = parse_unstructured_enquiry(text)
    
    # Also map extracted fields to contact model naming for convenience
    response_data = {
        'status': 'success',
        'data': {
            'first_name': extracted.get('first_name'),
            'last_name': extracted.get('last_name'),
            'phone': extracted.get('phone'),
            'email': extracted.get('email'),
            'preferred_configurations': extracted.get('configuration'),
            'preferred_facing': extracted.get('facing'),
            'budget_min': extracted.get('budget_min'),
            'budget_max': extracted.get('budget_max'),
            'city': extracted.get('location'),
            'temperature': extracted.get('urgency'),
            'notes': text,
            'confidence': extracted.get('confidence')
        },
        **extracted
    }
    return jsonify(response_data)

@leads_bp.route('/new', methods=['GET', 'POST'])
@login_required
def create_lead():
    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip() or None
        phone = request.form.get('phone', '').strip() or None
        whatsapp_number = request.form.get('whatsapp_number', '').strip() or phone
        city = request.form.get('city', '').strip() or None
        
        contact_type = request.form.get('contact_type', 'buyer')
        source = request.form.get('source', 'website')
        lifecycle_stage = request.form.get('lifecycle_stage', 'new')
        temperature = request.form.get('temperature', 'warm')
        
        owner_agent_id = request.form.get('owner_agent_id', type=int) or current_user.id
        if current_user.role in ['sales_executive', 'telecaller']:
            owner_agent_id = current_user.id
            
        preferred_project_id = request.form.get('preferred_project_id', type=int) or None
        budget_min = request.form.get('budget_min', type=float) or None
        budget_max = request.form.get('budget_max', type=float) or None
        preferred_configurations = request.form.get('preferred_configurations', '').strip() or None
        preferred_facing = request.form.get('preferred_facing', '').strip() or None
        purchase_timeline = request.form.get('purchase_timeline', '').strip() or None
        notes = request.form.get('notes', '').strip() or None

        if not first_name or not last_name:
            flash('First name and Last name are required.', 'error')
            return render_template('leads/form.html', contact=None, projects=get_tenant_query(Project).all(), agents=get_tenant_query(User).all())

        contact = Contact(
            organization_id=current_user.organization_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            whatsapp_number=whatsapp_number,
            city=city,
            contact_type=contact_type,
            source=source,
            lifecycle_stage=lifecycle_stage,
            temperature=temperature,
            owner_agent_id=owner_agent_id,
            preferred_project_id=preferred_project_id,
            budget_min=budget_min,
            budget_max=budget_max,
            preferred_configurations=preferred_configurations,
            preferred_facing=preferred_facing,
            purchase_timeline=purchase_timeline,
            notes=notes,
            last_contacted_at=datetime.utcnow() if lifecycle_stage != 'new' else None,
            next_follow_up_at=datetime.utcnow() + timedelta(days=1)
        )

        db.session.add(contact)
        db.session.commit()

        # Log initial creation activity
        act = Activity(
            contact_id=contact.id,
            agent_id=current_user.id,
            type='note',
            title='Lead Created',
            notes=f"Lead registered via {source}. Preferences: {preferred_configurations or 'Any'}, Budget: ₹{budget_max or 0:,.0f}"
        )
        db.session.add(act)
        db.session.commit()

        log_audit('create', 'Contact', contact.id, new_values={'name': contact.full_name, 'phone': contact.phone, 'stage': contact.lifecycle_stage})
        flash(f'Lead {contact.full_name} created successfully.', 'success')
        return redirect(url_for('leads.view_lead', id=contact.id))

    projects = get_tenant_query(Project).all()
    agents = get_tenant_query(User).filter_by(is_active=True).all()
    return render_template(
        'leads/form.html',
        contact=None,
        projects=projects,
        agents=agents,
        stages=LIFECYCLE_STAGES,
        temperatures=TEMPERATURES,
        sources=SOURCES,
        contact_types=CONTACT_TYPES
    )

@leads_bp.route('/<int:id>', methods=['GET'])
@login_required
def view_lead(id):
    contact = get_tenant_query(Contact).filter_by(id=id).first_or_404()
    
    # Scoped records
    activities = Activity.query.filter_by(contact_id=contact.id).order_by(Activity.occurred_at.desc()).all()
    communications = Communication.query.filter_by(contact_id=contact.id).order_by(Communication.occurred_at.desc()).all()
    site_visits = SiteVisit.query.filter_by(contact_id=contact.id).order_by(SiteVisit.scheduled_at.desc()).all()
    deals = Deal.query.filter_by(contact_id=contact.id).all()
    tasks = Task.query.filter_by(related_contact_id=contact.id).order_by(Task.due_date.asc()).all()

    # AI Matching with real inventory units
    inventory_units = get_tenant_query(InventoryUnit).all()
    property_matches = match_customer_with_inventory(contact, inventory_units, limit=6)

    # Compute AI Priority breakdown
    score, rec_action, why, signals, confidence = compute_lead_priority_score(contact, site_visits, deals, tasks)

    projects = get_tenant_query(Project).all()
    agents = get_tenant_query(User).filter_by(is_active=True).all()

    return render_template(
        'leads/detail.html',
        contact=contact,
        activities=activities,
        communications=communications,
        site_visits=site_visits,
        deals=deals,
        tasks=tasks,
        property_matches=property_matches,
        ai_score=score,
        ai_action=rec_action,
        ai_why=why,
        ai_signals=signals,
        ai_confidence=confidence,
        projects=projects,
        agents=agents,
        stages=LIFECYCLE_STAGES,
        temperatures=TEMPERATURES
    )

@leads_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_lead(id):
    contact = get_tenant_query(Contact).filter_by(id=id).first_or_404()

    if request.method == 'POST':
        old_vals = {'stage': contact.lifecycle_stage, 'temperature': contact.temperature, 'agent': contact.owner_agent_id}
        
        contact.first_name = request.form.get('first_name', '').strip()
        contact.last_name = request.form.get('last_name', '').strip()
        contact.email = request.form.get('email', '').strip() or None
        contact.phone = request.form.get('phone', '').strip() or None
        contact.whatsapp_number = request.form.get('whatsapp_number', '').strip() or None
        contact.city = request.form.get('city', '').strip() or None
        contact.contact_type = request.form.get('contact_type')
        contact.source = request.form.get('source')
        contact.lifecycle_stage = request.form.get('lifecycle_stage')
        contact.temperature = request.form.get('temperature')
        contact.budget_min = request.form.get('budget_min', type=float) or None
        contact.budget_max = request.form.get('budget_max', type=float) or None
        contact.preferred_configurations = request.form.get('preferred_configurations', '').strip() or None
        contact.preferred_facing = request.form.get('preferred_facing', '').strip() or None
        contact.purchase_timeline = request.form.get('purchase_timeline', '').strip() or None
        contact.notes = request.form.get('notes', '').strip() or None
        
        if request.form.get('preferred_project_id'):
            contact.preferred_project_id = int(request.form.get('preferred_project_id'))
        if current_user.is_admin_or_manager and request.form.get('owner_agent_id'):
            contact.owner_agent_id = int(request.form.get('owner_agent_id'))

        db.session.commit()
        log_audit('update', 'Contact', contact.id, old_values=old_vals, new_values={'stage': contact.lifecycle_stage, 'temperature': contact.temperature})
        flash('Contact details updated successfully.', 'success')
        return redirect(url_for('leads.view_lead', id=contact.id))

    projects = get_tenant_query(Project).all()
    agents = get_tenant_query(User).filter_by(is_active=True).all()
    return render_template(
        'leads/form.html',
        contact=contact,
        projects=projects,
        agents=agents,
        stages=LIFECYCLE_STAGES,
        temperatures=TEMPERATURES,
        sources=SOURCES,
        contact_types=CONTACT_TYPES
    )

@leads_bp.route('/<int:id>/stage', methods=['POST'])
@login_required
def update_stage(id):
    contact = get_tenant_query(Contact).filter_by(id=id).first_or_404()
    new_stage = request.form.get('lifecycle_stage')
    
    if new_stage in LIFECYCLE_STAGES:
        old_stage = contact.lifecycle_stage
        contact.lifecycle_stage = new_stage
        contact.last_contacted_at = datetime.utcnow()
        
        act = Activity(
            contact_id=contact.id,
            agent_id=current_user.id,
            type='stage_change',
            title='Stage Updated',
            notes=f"Lifecycle stage moved from {old_stage.replace('_', ' ').title()} to {new_stage.replace('_', ' ').title()}"
        )
        db.session.add(act)
        db.session.commit()
        log_audit('stage_change', 'Contact', contact.id, old_values={'stage': old_stage}, new_values={'stage': new_stage})
        flash(f"Stage changed to {new_stage.replace('_', ' ').title()}", "success")

    if request.headers.get('HX-Request'):
        return render_template('leads/_stage_badge.html', contact=contact)
    return redirect(url_for('leads.view_lead', id=contact.id))

@leads_bp.route('/<int:id>/activities', methods=['POST'])
@login_required
def log_activity(id):
    contact = get_tenant_query(Contact).filter_by(id=id).first_or_404()
    activity_type = request.form.get('type', 'note')
    title = request.form.get('title', '').strip() or f"{activity_type.title()} Logged"
    notes = request.form.get('notes', '').strip()

    if notes or title:
        act = Activity(
            contact_id=contact.id,
            agent_id=current_user.id,
            type=activity_type,
            title=title,
            notes=notes,
            occurred_at=datetime.utcnow()
        )
        contact.last_contacted_at = datetime.utcnow()
        db.session.add(act)
        db.session.commit()
        flash('Activity logged successfully.', 'success')

    activities = Activity.query.filter_by(contact_id=contact.id).order_by(Activity.occurred_at.desc()).all()
    if request.headers.get('HX-Request'):
        return render_template('leads/_activity_timeline.html', activities=activities, contact=contact)
    return redirect(url_for('leads.view_lead', id=contact.id))

@leads_bp.route('/<int:id>/communication', methods=['POST'])
@leads_bp.route('/<int:id>/communications', methods=['POST'])
@login_required
def log_communication(id):
    contact = get_tenant_query(Contact).filter_by(id=id).first_or_404()
    channel = request.form.get('channel', 'whatsapp')
    subject = request.form.get('subject', '').strip() or None
    message_body = request.form.get('message_body', '').strip()

    if message_body:
        comm = Communication(
            organization_id=current_user.organization_id,
            contact_id=contact.id,
            user_id=current_user.id,
            channel=channel,
            direction='outbound',
            subject=subject,
            message_body=message_body,
            status='sent',
            occurred_at=datetime.utcnow()
        )
        contact.last_contacted_at = datetime.utcnow()
        
        # Also log as an activity in timeline
        act = Activity(
            contact_id=contact.id,
            agent_id=current_user.id,
            type=channel,
            title=f"Sent {channel.upper()}: {subject or 'Direct Message'}",
            notes=message_body[:300]
        )
        db.session.add_all([comm, act])
        db.session.commit()
        flash(f"{channel.upper()} message recorded on customer profile.", "success")

    return redirect(url_for('leads.view_lead', id=contact.id))
