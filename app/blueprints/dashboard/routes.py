from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Contact, Project, InventoryUnit, SiteVisit, Deal, Negotiation, Booking, PaymentSchedule, Task, User, AuditLog
from app.services.auth_guard import get_tenant_query
from app.services.ai import get_priority_action_queue, scan_deal_risks

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/', methods=['GET'])
@login_required
def index():
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = now.replace(hour=23, minute=59, second=59, microsecond=999999)
    week_end = now + timedelta(days=7)

    # Scoped Queries
    contacts_q = get_tenant_query(Contact)
    projects_q = get_tenant_query(Project)
    units_q = get_tenant_query(InventoryUnit)
    visits_q = get_tenant_query(SiteVisit)
    deals_q = get_tenant_query(Deal)
    bookings_q = get_tenant_query(Booking)
    tasks_q = get_tenant_query(Task)
    users_q = get_tenant_query(User)

    if current_user.role in ['sales_executive', 'telecaller']:
        contacts_q = contacts_q.filter(Contact.owner_agent_id == current_user.id)
        deals_q = deals_q.filter(Deal.salesperson_id == current_user.id)
        visits_q = visits_q.filter(SiteVisit.salesperson_id == current_user.id)
        tasks_q = tasks_q.filter(Task.assigned_to_agent_id == current_user.id)

    contacts = contacts_q.all()
    projects = projects_q.all()
    units = units_q.all()
    visits = visits_q.all()
    deals = deals_q.all()
    bookings = bookings_q.all()
    tasks = tasks_q.all()
    users = users_q.all()

    # 1. KPI Calculations
    new_leads_count = sum(1 for c in contacts if c.lifecycle_stage == 'new' or (c.created_at and c.created_at >= today_start - timedelta(days=7)))
    followups_due_today = sum(1 for c in contacts if c.next_follow_up_at and c.next_follow_up_at <= today_end and c.next_follow_up_at >= today_start)
    overdue_followups = sum(1 for c in contacts if c.next_follow_up_at and c.next_follow_up_at < today_start and c.lifecycle_stage not in ['won', 'lost'])
    
    site_visits_count = len(visits)
    upcoming_site_visits = [v for v in visits if v.status in ['scheduled', 'confirmed'] and v.scheduled_at >= today_start and v.scheduled_at <= week_end]
    upcoming_site_visits.sort(key=lambda x: x.scheduled_at)

    bookings_count = len(bookings)
    total_revenue = sum(float(b.total_agreement_value) for b in bookings if b.status != 'cancelled')
    
    all_payment_schedules = PaymentSchedule.query.join(Booking).filter(Booking.organization_id == current_user.organization_id).all() if current_user.organization_id else PaymentSchedule.query.all()
    outstanding_payments = sum(float(ps.amount - ps.paid_amount) for ps in all_payment_schedules if ps.status != 'received' and ps.status != 'waived')
    overdue_payments = [ps for ps in all_payment_schedules if ps.is_overdue]

    # 2. AI Priority Action Queue ("What Should I Do Now?")
    priority_queue = get_priority_action_queue(contacts, visits, deals, tasks, limit=6)

    # 3. Deal Risk Radar Alerts
    risk_alerts = scan_deal_risks(deals, contacts, visits)[:5]

    # 4. Pending Discount Approvals for Managers
    pending_approvals = Negotiation.query.join(Deal).filter(
        Negotiation.discount_status == 'pending_manager'
    ).all() if current_user.is_admin_or_manager else []

    # 5. Tasks Lists
    tasks_due_today = [t for t in tasks if t.status == 'pending' and t.due_date and t.due_date <= today_end]
    tasks_due_today.sort(key=lambda x: x.due_date)

    return render_template(
        'dashboard/index.html',
        contacts_count=len(contacts),
        new_leads_count=new_leads_count,
        followups_due_today=followups_due_today,
        overdue_followups=overdue_followups,
        site_visits_count=site_visits_count,
        upcoming_site_visits=upcoming_site_visits,
        bookings_count=bookings_count,
        total_revenue=total_revenue,
        outstanding_payments=outstanding_payments,
        overdue_payments=overdue_payments,
        priority_queue=priority_queue,
        risk_alerts=risk_alerts,
        pending_approvals=pending_approvals,
        tasks_due_today=tasks_due_today,
        projects=projects,
        deals=deals
    )
