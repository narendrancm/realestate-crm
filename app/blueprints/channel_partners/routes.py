from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models import ChannelPartner, Commission, Contact, Booking, CP_TIERS
from app.services.auth_guard import get_tenant_query, log_audit, roles_required

channel_partners_bp = Blueprint('channel_partners', __name__)

@channel_partners_bp.route('/', methods=['GET'])
@login_required
def list_partners():
    partners = get_tenant_query(ChannelPartner).all()
    all_commissions = Commission.query.join(ChannelPartner).filter(
        ChannelPartner.organization_id == current_user.organization_id
    ).all() if current_user.organization_id else Commission.query.all()

    total_commission_paid = sum(float(c.commission_amount) for c in all_commissions if c.status == 'paid')
    total_commission_pending = sum(float(c.commission_amount) for c in all_commissions if c.status in ['eligible', 'approved'])

    return render_template(
        'channel_partners/list.html',
        partners=partners,
        tiers=CP_TIERS,
        total_commission_paid=total_commission_paid,
        total_commission_pending=total_commission_pending
    )

@channel_partners_bp.route('/new', methods=['POST'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager')
def create_partner():
    firm_name = request.form.get('firm_name', '').strip()
    contact_person = request.form.get('contact_person', '').strip()
    email = request.form.get('email', '').strip().lower()
    phone = request.form.get('phone', '').strip()
    rera_id = request.form.get('rera_registration', '').strip() or None
    tier = request.form.get('tier', 'silver')
    rate = request.form.get('commission_rate_percent', type=float) or 2.00
    bank_details = request.form.get('bank_details', '').strip() or None

    if not firm_name or not contact_person or not phone:
        flash('Firm Name, Contact Person, and Phone are required.', 'error')
        return redirect(url_for('channel_partners.list_partners'))

    partner = ChannelPartner(
        organization_id=current_user.organization_id,
        firm_name=firm_name,
        contact_person=contact_person,
        email=email,
        phone=phone,
        rera_registration=rera_id,
        tier=tier,
        commission_rate_percent=rate,
        bank_details=bank_details,
        is_active=True
    )

    db.session.add(partner)
    db.session.commit()
    log_audit('create_channel_partner', 'ChannelPartner', partner.id, new_values={'firm_name': firm_name, 'tier': tier, 'rate': rate})
    flash(f"Channel Partner '{firm_name}' registered successfully.", "success")
    return redirect(url_for('channel_partners.list_partners'))

@channel_partners_bp.route('/commissions/<int:id>/pay', methods=['POST'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager', 'finance')
def pay_commission(id):
    commission = Commission.query.get_or_404(id)
    ref = request.form.get('payout_reference', '').strip() or f"CP-PAY-{datetime.utcnow().strftime('%Y%m%d%H%M')}"
    
    commission.status = 'paid'
    commission.paid_date = datetime.utcnow().date()
    commission.payout_reference = ref
    commission.approved_by_user_id = current_user.id

    db.session.commit()
    log_audit('pay_commission', 'Commission', commission.id, new_values={'amount': float(commission.commission_amount), 'ref': ref})
    flash(f"Commission of ₹{commission.commission_amount:,.0f} marked as PAID. Reference: {ref}", "success")
    return redirect(url_for('channel_partners.list_partners'))
