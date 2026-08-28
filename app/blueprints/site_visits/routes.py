from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models import SiteVisit, Contact, Project, InventoryUnit, User, Activity, VISIT_STATUSES, BUDGET_REACTIONS, OBJECTION_TYPES
from app.services.auth_guard import get_tenant_query, log_audit

site_visits_bp = Blueprint('site_visits', __name__)

@site_visits_bp.route('/', methods=['GET'])
@login_required
def list_site_visits():
    query = get_tenant_query(SiteVisit)

    if current_user.role in ['sales_executive', 'telecaller']:
        query = query.filter(SiteVisit.salesperson_id == current_user.id)

    status_filter = request.args.get('status')
    project_filter = request.args.get('project_id', type=int)
    agent_filter = request.args.get('salesperson_id', type=int)
    view_mode = request.args.get('view', 'list') # list, calendar

    if status_filter:
        query = query.filter(SiteVisit.status == status_filter)
    if project_filter:
        query = query.filter(SiteVisit.project_id == project_filter)
    if agent_filter and current_user.is_admin_or_manager:
        query = query.filter(SiteVisit.salesperson_id == agent_filter)

    visits = query.order_by(SiteVisit.scheduled_at.desc()).all()
    projects = get_tenant_query(Project).all()
    agents = get_tenant_query(User).filter_by(is_active=True).all()
    contacts = get_tenant_query(Contact).filter(Contact.lifecycle_stage.notin_(['won', 'lost'])).all()
    units = get_tenant_query(InventoryUnit).filter(InventoryUnit.status.in_(['available', 'hold'])).all()

    return render_template(
        'site_visits/list.html',
        visits=visits,
        projects=projects,
        agents=agents,
        contacts=contacts,
        units=units,
        statuses=VISIT_STATUSES,
        view_mode=view_mode
    )

@site_visits_bp.route('/new', methods=['POST'])
@site_visits_bp.route('/schedule', methods=['POST'])
@login_required
def schedule_site_visit():
    contact_id = request.form.get('contact_id', type=int)
    project_id = request.form.get('project_id', type=int)
    unit_id = request.form.get('unit_id', type=int) or None
    salesperson_id = request.form.get('salesperson_id', type=int) or current_user.id
    scheduled_str = request.form.get('scheduled_at')
    pickup_required = True if request.form.get('pickup_required') else False
    pickup_location = request.form.get('pickup_location', '').strip() or None
    cab_driver_details = request.form.get('cab_driver_details', '').strip() or None

    if not contact_id or not project_id or not scheduled_str:
        flash('Contact, Project, and Date/Time are required to schedule a site visit.', 'error')
        return redirect(url_for('site_visits.list_site_visits'))

    try:
        scheduled_at = datetime.strptime(scheduled_str, '%Y-%m-%dT%H:%M')
    except ValueError:
        try:
            scheduled_at = datetime.strptime(scheduled_str, '%Y-%m-%d %H:%M')
        except ValueError:
            scheduled_at = datetime.utcnow() + timedelta(days=1)

    visit = SiteVisit(
        organization_id=current_user.organization_id,
        contact_id=contact_id,
        project_id=project_id,
        unit_id=unit_id,
        salesperson_id=salesperson_id,
        scheduled_at=scheduled_at,
        status='scheduled',
        pickup_required=pickup_required,
        pickup_location=pickup_location,
        cab_driver_details=cab_driver_details
    )

    # Auto-update contact stage to site_visit_scheduled
    contact = Contact.query.get(contact_id)
    if contact and contact.lifecycle_stage in ['new', 'attempted', 'contacted', 'qualified']:
        contact.lifecycle_stage = 'site_visit_scheduled'
        contact.next_follow_up_at = scheduled_at

    db.session.add(visit)
    db.session.commit()

    # Log in contact activity timeline
    act = Activity(
        contact_id=contact_id,
        agent_id=current_user.id,
        type='site_visit',
        title=f"Site Visit Scheduled: {visit.project.name if visit.project else 'Property'}",
        notes=f"Scheduled for {scheduled_at.strftime('%b %d, %Y at %I:%M %p')}. Pickup: {'Yes - ' + str(pickup_location) if pickup_required else 'Self'}"
    )
    db.session.add(act)
    db.session.commit()

    log_audit('schedule_site_visit', 'SiteVisit', visit.id, new_values={'contact_id': contact_id, 'project_id': project_id, 'date': str(scheduled_at)})
    flash(f"Site visit scheduled for {contact.full_name if contact else 'client'}.", "success")
    return redirect(url_for('site_visits.list_site_visits'))

@site_visits_bp.route('/<int:id>/status', methods=['POST'])
@login_required
def update_status(id):
    visit = get_tenant_query(SiteVisit).filter_by(id=id).first_or_404()
    new_status = request.form.get('status')

    if new_status in VISIT_STATUSES:
        old_status = visit.status
        visit.status = new_status
        if new_status == 'completed' and not visit.completed_at:
            visit.completed_at = datetime.utcnow()
        db.session.commit()
        log_audit('update_visit_status', 'SiteVisit', visit.id, old_values={'status': old_status}, new_values={'status': new_status})
        flash(f"Visit status updated to {new_status.replace('_', ' ').title()}", "info")

    return redirect(url_for('site_visits.list_site_visits'))

@site_visits_bp.route('/<int:id>/feedback', methods=['POST'])
@login_required
def submit_feedback(id):
    visit = get_tenant_query(SiteVisit).filter_by(id=id).first_or_404()
    
    interest_level = request.form.get('interest_level', type=int)
    budget_reaction = request.form.get('budget_reaction')
    objections = request.form.getlist('objections') # Multi-select list
    objections_str = ", ".join(objections) if objections else request.form.get('custom_objection', '')
    preferred_unit = request.form.get('preferred_unit_number', '').strip() or None
    next_action = request.form.get('next_action', '').strip() or None
    purchase_timeline = request.form.get('purchase_timeline', '').strip() or None
    feedback_notes = request.form.get('feedback_notes', '').strip() or None

    visit.status = 'completed'
    visit.completed_at = datetime.utcnow()
    visit.interest_level = interest_level
    visit.budget_reaction = budget_reaction
    visit.objections = objections_str
    visit.preferred_unit_number = preferred_unit
    visit.next_action = next_action
    visit.purchase_timeline = purchase_timeline
    visit.feedback_notes = feedback_notes

    # Advance contact lifecycle stage
    contact = visit.contact
    if contact:
        contact.lifecycle_stage = 'site_visit_completed'
        if interest_level and interest_level >= 4:
            contact.temperature = 'hot'
            contact.lead_health = min(98, (contact.lead_health or 70) + 15)
        elif interest_level and interest_level <= 2:
            contact.temperature = 'cold'
            contact.lead_health = max(20, (contact.lead_health or 70) - 20)
        contact.last_contacted_at = datetime.utcnow()
        contact.next_follow_up_at = datetime.utcnow() + timedelta(days=1)

        # Log detailed post-visit activity
        act = Activity(
            contact_id=contact.id,
            agent_id=current_user.id,
            type='meeting',
            title=f"Site Visit Completed — Rating: {interest_level}/5 ⭐",
            notes=f"Feedback: {feedback_notes or 'No notes'}\nReaction: {budget_reaction}\nObjections: {objections_str or 'None'}\nNext Action: {next_action or 'Follow-up call'}"
        )
        db.session.add(act)

    db.session.commit()
    log_audit('site_visit_feedback', 'SiteVisit', visit.id, new_values={'interest': interest_level, 'reaction': budget_reaction, 'next_action': next_action})
    flash("Post-visit feedback captured successfully. Lead score updated.", "success")
    return redirect(url_for('site_visits.list_site_visits'))
