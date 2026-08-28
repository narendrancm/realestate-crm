from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Project, Building, Floor, InventoryUnit, Contact, Deal, SiteVisit, UNIT_STATUSES, UNIT_TYPES, FACINGS
from app.services.auth_guard import get_tenant_query, log_audit, roles_required
from app.services.ai import match_customer_with_inventory

inventory_bp = Blueprint('inventory', __name__)

@inventory_bp.route('/', methods=['GET'])
@inventory_bp.route('/projects', methods=['GET'])
@login_required
def list_projects():
    projects = get_tenant_query(Project).all()
    all_units = get_tenant_query(InventoryUnit).all()
    
    total_units_count = len(all_units)
    available_count = sum(1 for u in all_units if u.status == 'available')
    hold_count = sum(1 for u in all_units if u.status == 'hold')
    booked_count = sum(1 for u in all_units if u.status in ['booked', 'sold'])
    
    total_inventory_value = sum(float(u.total_price) for u in all_units)
    sold_revenue = sum(float(u.total_price) for u in all_units if u.status in ['booked', 'sold'])
    asp = (sold_revenue / booked_count) if booked_count > 0 else (total_inventory_value / total_units_count if total_units_count > 0 else 0)

    return render_template(
        'inventory/projects.html',
        projects=projects,
        total_units_count=total_units_count,
        available_count=available_count,
        hold_count=hold_count,
        booked_count=booked_count,
        total_inventory_value=total_inventory_value,
        sold_revenue=sold_revenue,
        asp=asp
    )

@inventory_bp.route('/projects/<int:id>', methods=['GET'])
@login_required
def view_project(id):
    project = get_tenant_query(Project).filter_by(id=id).first_or_404()
    
    # Filter units by building or type or status
    building_id = request.args.get('building_id', type=int)
    status_filter = request.args.get('status')
    type_filter = request.args.get('unit_type')
    facing_filter = request.args.get('facing')

    buildings = project.buildings
    active_building = None
    if building_id:
        active_building = next((b for b in buildings if b.id == building_id), None)
    if not active_building and buildings:
        active_building = buildings[0]

    # Query units in project
    units_q = InventoryUnit.query.filter_by(project_id=project.id)
    if active_building:
        units_q = units_q.filter_by(building_id=active_building.id)
    if status_filter:
        units_q = units_q.filter_by(status=status_filter)
    if type_filter:
        units_q = units_q.filter_by(unit_type=type_filter)
    if facing_filter:
        units_q = units_q.filter_by(facing=facing_filter)

    filtered_units = units_q.all()
    all_project_units = project.units

    # Structure units by Floor for Visual Tower Grid
    floors_with_units = []
    if active_building:
        for floor in active_building.floors:
            floor_units = [u for u in filtered_units if u.floor_id == floor.id]
            floors_with_units.append({
                'floor': floor,
                'floor_number': floor.floor_number,
                'units': floor_units
            })
        # Sort top floor down to ground floor for natural architectural elevation view
        floors_with_units.sort(key=lambda x: x['floor_number'], reverse=True)

    contacts = get_tenant_query(Contact).filter(Contact.lifecycle_stage.notin_(['won', 'lost'])).all()

    return render_template(
        'inventory/project_detail.html',
        project=project,
        buildings=buildings,
        active_building=active_building,
        floors_with_units=floors_with_units,
        all_units_count=len(all_project_units),
        available_count=project.available_units_count,
        hold_count=project.hold_units_count,
        booked_count=project.booked_units_count,
        unit_types=UNIT_TYPES,
        facings=FACINGS,
        unit_statuses=UNIT_STATUSES,
        contacts=contacts,
        selected_status=status_filter,
        selected_type=type_filter
    )

@inventory_bp.route('/units/<int:id>', methods=['GET'])
@login_required
def get_unit_details(id):
    unit = get_tenant_query(InventoryUnit).filter_by(id=id).first_or_404()
    interested_contacts = get_tenant_query(Contact).filter(
        (Contact.preferred_project_id == unit.project_id) |
        (Contact.preferred_configurations.ilike(f"%{unit.unit_type}%"))
    ).limit(5).all()

    if request.headers.get('HX-Request') or request.args.get('modal'):
        contacts = get_tenant_query(Contact).filter(Contact.lifecycle_stage.notin_(['won', 'lost'])).all()
        return render_template('inventory/_unit_drawer.html', unit=unit, contacts=contacts, interested_contacts=interested_contacts)

    return jsonify({
        'id': unit.id,
        'unit_number': unit.unit_number,
        'unit_type': unit.unit_type,
        'carpet_area': unit.carpet_area_sqft,
        'super_builtup': unit.super_builtup_sqft,
        'facing': unit.facing,
        'base_price': float(unit.base_price),
        'total_price': float(unit.total_price),
        'status': unit.status,
        'hold_by': unit.hold_by_contact.full_name if unit.hold_by_contact else None
    })

@inventory_bp.route('/units/<int:id>/hold', methods=['POST'])
@login_required
def hold_unit(id):
    unit = get_tenant_query(InventoryUnit).filter_by(id=id).first_or_404()
    contact_id = request.form.get('contact_id', type=int)
    token_amount = request.form.get('token_amount', type=float) or 50000.00
    hold_days = request.form.get('hold_days', type=int) or 3

    if unit.status != 'available':
        flash('Unit is not available for hold.', 'error')
        return redirect(url_for('inventory.view_project', id=unit.project_id))

    unit.status = 'hold'
    unit.hold_by_contact_id = contact_id
    unit.hold_by_user_id = current_user.id
    unit.hold_token_amount = token_amount
    unit.hold_expires_at = datetime.utcnow() + timedelta(days=hold_days)
    
    db.session.commit()
    log_audit('hold_unit', 'InventoryUnit', unit.id, new_values={'contact_id': contact_id, 'token': token_amount, 'days': hold_days})
    flash(f'Unit {unit.unit_number} placed on HOLD for {hold_days} days.', 'success')
    return redirect(url_for('inventory.view_project', id=unit.project_id))

@inventory_bp.route('/units/<int:id>/release', methods=['POST'])
@login_required
def release_unit(id):
    unit = get_tenant_query(InventoryUnit).filter_by(id=id).first_or_404()
    old_contact = unit.hold_by_contact_id
    
    unit.status = 'available'
    unit.hold_by_contact_id = None
    unit.hold_by_user_id = None
    unit.hold_token_amount = None
    unit.hold_expires_at = None

    db.session.commit()
    log_audit('release_unit', 'InventoryUnit', unit.id, old_values={'contact_id': old_contact}, new_values={'status': 'available'})
    flash(f'Unit {unit.unit_number} released back to Available status.', 'info')
    return redirect(url_for('inventory.view_project', id=unit.project_id))

@inventory_bp.route('/units/<int:id>/block', methods=['POST'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager')
def block_unit(id):
    unit = get_tenant_query(InventoryUnit).filter_by(id=id).first_or_404()
    reason = request.form.get('reason', 'Management hold')
    
    unit.status = 'blocked' if unit.status != 'blocked' else 'available'
    unit.notes = f"Blocked: {reason}" if unit.status == 'blocked' else None
    db.session.commit()
    
    log_audit('block_unit', 'InventoryUnit', unit.id, new_values={'status': unit.status})
    flash(f'Unit {unit.unit_number} status updated to {unit.status.upper()}.', 'info')
    return redirect(url_for('inventory.view_project', id=unit.project_id))

@inventory_bp.route('/matching', methods=['GET'])
@login_required
def property_matching_workbench():
    """
    Dedicated AI Property Matching Studio: Select any customer and get instantaneous compatibility matches.
    """
    contacts = get_tenant_query(Contact).filter(Contact.lifecycle_stage.notin_(['won', 'lost'])).all()
    selected_contact_id = request.args.get('contact_id', type=int)
    
    selected_contact = None
    matches = []
    if selected_contact_id:
        selected_contact = next((c for c in contacts if c.id == selected_contact_id), None)
        if selected_contact:
            units = get_tenant_query(InventoryUnit).all()
            matches = match_customer_with_inventory(selected_contact, units, limit=12)

    return render_template(
        'inventory/property_matching.html',
        contacts=contacts,
        selected_contact=selected_contact,
        matches=matches
    )
