import csv
import io
from flask import Blueprint, render_template, request, Response, jsonify
from flask_login import login_required, current_user
from app.models import Contact, Project, InventoryUnit, Deal, Booking, PaymentSchedule, User, LIFECYCLE_STAGES, SOURCES
from app.services.auth_guard import get_tenant_query, roles_required

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/', methods=['GET'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager', 'analyst', 'finance')
def index():
    contacts = get_tenant_query(Contact).all()
    projects = get_tenant_query(Project).all()
    units = get_tenant_query(InventoryUnit).all()
    deals = get_tenant_query(Deal).all()
    bookings = get_tenant_query(Booking).all()
    users = get_tenant_query(User).filter_by(is_active=True).all()

    # 1. Funnel Stages Breakdown
    funnel_data = []
    total_leads = len(contacts)
    for stage in LIFECYCLE_STAGES:
        count = sum(1 for c in contacts if c.lifecycle_stage == stage)
        pct = (count / total_leads * 100) if total_leads > 0 else 0
        funnel_data.append({'stage': stage.replace('_', ' ').title(), 'count': count, 'percent': round(pct, 1)})

    # 2. Source Attribution & Conversion
    source_stats = []
    for src in SOURCES:
        src_contacts = [c for c in contacts if c.source == src]
        if not src_contacts:
            continue
        won_count = sum(1 for c in src_contacts if c.lifecycle_stage in ['booking', 'won'])
        conv_rate = (won_count / len(src_contacts) * 100) if src_contacts else 0
        source_stats.append({
            'source': src.replace('_', ' ').title(),
            'leads': len(src_contacts),
            'won': won_count,
            'conversion_rate': round(conv_rate, 1)
        })
    source_stats.sort(key=lambda x: x['leads'], reverse=True)

    # 3. Salesperson Performance
    sales_reps = [u for u in users if u.role in ['sales_executive', 'sales_manager', 'agent']]
    rep_reports = []
    for u in sales_reps:
        u_contacts = [c for c in contacts if c.owner_agent_id == u.id]
        u_bookings = [b for b in bookings if b.salesperson_id == u.id and b.status != 'cancelled']
        closed_revenue = sum(float(b.total_agreement_value) for b in u_bookings)
        target = float(u.monthly_target or 10000000)
        target_pct = (closed_revenue / target * 100) if target > 0 else 0
        rep_reports.append({
            'user': u,
            'leads_count': len(u_contacts),
            'bookings_count': len(u_bookings),
            'closed_revenue': closed_revenue,
            'target': target,
            'target_achievement': round(target_pct, 1)
        })
    rep_reports.sort(key=lambda x: x['closed_revenue'], reverse=True)

    # 4. Project Velocity
    project_velocity = []
    for p in projects:
        p_units = [u for u in units if u.project_id == p.id]
        sold = sum(1 for u in p_units if u.status in ['booked', 'sold'])
        avail = sum(1 for u in p_units if u.status == 'available')
        p_revenue = sum(float(u.total_price) for u in p_units if u.status in ['booked', 'sold'])
        project_velocity.append({
            'project': p,
            'total_units': len(p_units),
            'sold_units': sold,
            'available_units': avail,
            'revenue': p_revenue
        })

    total_pipeline_val = sum(float(d.deal_value) for d in deals if d.stage not in ['won', 'lost'])
    total_booked_rev = sum(float(b.total_agreement_value) for b in bookings if b.status != 'cancelled')

    return render_template(
        'reports/index.html',
        funnel_data=funnel_data,
        source_stats=source_stats,
        rep_reports=rep_reports,
        project_velocity=project_velocity,
        total_leads=total_leads,
        total_pipeline_val=total_pipeline_val,
        total_booked_rev=total_booked_rev
    )

@reports_bp.route('/export/<report_type>', methods=['GET'])
@reports_bp.route('/export', methods=['GET'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager', 'finance')
def export_csv(report_type=None):
    report_type = report_type or request.args.get('type') or request.args.get('report_type') or 'leads'
    output = io.StringIO()
    writer = csv.writer(output)

    if report_type == 'leads':
        contacts = get_tenant_query(Contact).all()
        writer.writerow(['ID', 'First Name', 'Last Name', 'Email', 'Phone', 'Stage', 'Temperature', 'Source', 'Budget Max', 'Created At'])
        for c in contacts:
            writer.writerow([c.id, c.first_name, c.last_name, c.email, c.phone, c.lifecycle_stage, c.temperature, c.source, c.budget_max, c.created_at])
        filename = "leads_export.csv"
    elif report_type == 'bookings':
        bookings = get_tenant_query(Booking).all()
        writer.writerow(['Booking Number', 'Client Name', 'Unit Number', 'Agreement Value', 'Paid Amount', 'Status', 'Booking Date'])
        for b in bookings:
            writer.writerow([b.booking_number, b.contact.full_name if b.contact else '', b.unit.unit_number if b.unit else '', b.total_agreement_value, b.total_paid_amount, b.status, b.booking_date])
        filename = "bookings_export.csv"
    elif report_type == 'inventory':
        units = get_tenant_query(InventoryUnit).all()
        writer.writerow(['Unit Number', 'Project', 'Type', 'Carpet Area', 'Facing', 'Total Price', 'Status'])
        for u in units:
            writer.writerow([u.unit_number, u.project.name if u.project else '', u.unit_type, u.carpet_area_sqft, u.facing, u.total_price, u.status])
        filename = "inventory_export.csv"
    else:
        return "Invalid export type", 400

    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )
