from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Deal, Contact, Project, InventoryUnit, User, Activity, PIPELINE_STAGES
from app.services.auth_guard import get_tenant_query, log_audit

pipeline_bp = Blueprint('pipeline', __name__)

@pipeline_bp.route('/', methods=['GET'])
@login_required
def kanban():
    query = get_tenant_query(Deal)

    if current_user.role in ['sales_executive', 'telecaller']:
        query = query.filter(Deal.salesperson_id == current_user.id)

    project_filter = request.args.get('project_id', type=int)
    agent_filter = request.args.get('salesperson_id', type=int)

    if project_filter:
        query = query.filter(Deal.project_id == project_filter)
    if agent_filter and current_user.is_admin_or_manager:
        query = query.filter(Deal.salesperson_id == agent_filter)

    deals = query.order_by(Deal.updated_at.desc()).all()
    projects = get_tenant_query(Project).all()
    agents = get_tenant_query(User).filter_by(is_active=True).all()
    contacts = get_tenant_query(Contact).filter(Contact.lifecycle_stage.notin_(['won', 'lost'])).all()
    units = get_tenant_query(InventoryUnit).filter(InventoryUnit.status.in_(['available', 'hold'])).all()

    # Calculate days in stage and stage grouping
    now = datetime.utcnow()
    pipeline_groups = {}
    stage_totals = {}

    for stage in PIPELINE_STAGES:
        stage_deals = [d for d in deals if d.stage == stage]
        pipeline_groups[stage] = stage_deals
        stage_totals[stage] = {
            'count': len(stage_deals),
            'value': sum(float(d.deal_value) for d in stage_deals)
        }

    total_active_pipeline = sum(float(d.deal_value) for d in deals if d.stage not in ['won', 'lost'])

    return render_template(
        'pipeline/kanban.html',
        pipeline_groups=pipeline_groups,
        stage_totals=stage_totals,
        stages=PIPELINE_STAGES,
        projects=projects,
        agents=agents,
        contacts=contacts,
        units=units,
        total_active_pipeline=total_active_pipeline
    )

@pipeline_bp.route('/new', methods=['POST'])
@pipeline_bp.route('/deals/new', methods=['POST'])
@login_required
def create_deal():
    title = request.form.get('title', '').strip()
    contact_id = request.form.get('contact_id', type=int)
    project_id = request.form.get('project_id', type=int)
    unit_id = request.form.get('unit_id', type=int) or None
    salesperson_id = request.form.get('salesperson_id', type=int) or current_user.id
    deal_value = request.form.get('deal_value', type=float)
    stage = request.form.get('stage', 'new')

    if not title or not contact_id or not project_id or not deal_value:
        flash('Deal Title, Customer, Project, and Value are required.', 'error')
        return redirect(url_for('pipeline.kanban'))

    deal = Deal(
        organization_id=current_user.organization_id,
        title=title,
        contact_id=contact_id,
        project_id=project_id,
        unit_id=unit_id,
        salesperson_id=salesperson_id,
        deal_value=deal_value,
        stage=stage,
        health_score=75,
        last_stage_change_at=datetime.utcnow()
    )

    db.session.add(deal)
    db.session.commit()
    log_audit('create_deal', 'Deal', deal.id, new_values={'title': title, 'value': deal_value, 'stage': stage})
    flash(f"Deal '{title}' (₹{deal_value:,.0f}) added to sales pipeline.", "success")
    return redirect(url_for('pipeline.kanban'))

@pipeline_bp.route('/<int:id>/move', methods=['POST'])
@pipeline_bp.route('/deals/<int:id>/move', methods=['POST'])
@login_required
def move_stage(id):
    deal = get_tenant_query(Deal).filter_by(id=id).first_or_404()
    new_stage = request.form.get('stage')

    if new_stage in PIPELINE_STAGES:
        old_stage = deal.stage
        deal.stage = new_stage
        deal.last_stage_change_at = datetime.utcnow()
        deal.days_in_stage = 0

        # Adjust probability based on stage
        prob_map = {
            'new': 15, 'contacted': 25, 'qualified': 40, 'site_visit': 60,
            'negotiation': 80, 'booking': 95, 'won': 100, 'lost': 0
        }
        deal.probability_percent = prob_map.get(new_stage, deal.probability_percent)

        # Sync contact stage if applicable
        if deal.contact and new_stage in ['site_visit', 'negotiation', 'booking', 'won', 'lost']:
            deal.contact.lifecycle_stage = new_stage

        db.session.commit()
        log_audit('move_deal_stage', 'Deal', deal.id, old_values={'stage': old_stage}, new_values={'stage': new_stage})
        flash(f"Deal moved to {new_stage.replace('_', ' ').title()}", "info")

    if request.headers.get('HX-Request'):
        return jsonify({'status': 'ok', 'new_stage': new_stage})

    return redirect(url_for('pipeline.kanban'))
