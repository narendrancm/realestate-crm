import uuid
from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Deal, Negotiation, Booking, PaymentSchedule, InventoryUnit, Contact, Project, ChannelPartner, Document
from app.services.auth_guard import get_tenant_query, log_audit, roles_required

deal_room_bp = Blueprint('deal_room', __name__)

@deal_room_bp.route('/', methods=['GET'])
@login_required
def list_deals():
    query = get_tenant_query(Deal).filter(Deal.stage.in_(['site_visit', 'negotiation', 'booking', 'won']))
    deals = query.order_by(Deal.updated_at.desc()).all()
    return render_template('deal_room/list.html', deals=deals)

@deal_room_bp.route('/<int:id>', methods=['GET'])
@login_required
def view_deal_room(id):
    deal = get_tenant_query(Deal).filter_by(id=id).first_or_404()
    negotiations = Negotiation.query.filter_by(deal_id=deal.id).order_by(Negotiation.created_at.desc()).all()
    latest_neg = negotiations[0] if negotiations else None
    
    unit = deal.unit or (latest_neg.unit if latest_neg else None)
    contact = deal.contact
    project = deal.project
    
    # Check if a booking already exists
    existing_booking = Booking.query.filter_by(deal_id=deal.id).first()
    channel_partners = get_tenant_query(ChannelPartner).filter_by(is_active=True).all()
    documents = Document.query.filter_by(contact_id=contact.id).all() if contact else []

    return render_template(
        'deal_room/detail.html',
        deal=deal,
        negotiations=negotiations,
        latest_neg=latest_neg,
        unit=unit,
        contact=contact,
        project=project,
        existing_booking=existing_booking,
        channel_partners=channel_partners,
        documents=documents
    )

@deal_room_bp.route('/<int:id>/negotiate', methods=['POST'])
@login_required
def submit_negotiation(id):
    deal = get_tenant_query(Deal).filter_by(id=id).first_or_404()
    
    original_price = request.form.get('original_price', type=float) or float(deal.unit.total_price if deal.unit else deal.deal_value)
    quoted_price = request.form.get('quoted_price', type=float) or original_price
    discount_amount = request.form.get('discount_amount', type=float) or 0.00
    offer_price = request.form.get('offer_price', type=float) or (quoted_price - discount_amount)
    payment_plan = request.form.get('payment_plan_type', 'construction_linked')
    
    discount_percent = (discount_amount / original_price * 100) if original_price > 0 else 0.0

    # AI Discount Anomaly Check
    # Discounter higher than 5% triggers manager approval; >8% triggers high-risk anomaly warning
    is_anomaly = False
    anomaly_reason = None
    discount_status = 'not_required'

    if discount_percent > 8.0:
        is_anomaly = True
        discount_status = 'pending_manager'
        anomaly_reason = f"Abnormal Discount Alert: Requested {discount_percent:.1f}% discount exceeds the standard 5% threshold. Executive approval required."
    elif discount_percent > 4.0:
        discount_status = 'pending_manager'
        anomaly_reason = f"Manager approval required for {discount_percent:.1f}% discount."

    negotiation = Negotiation(
        deal_id=deal.id,
        unit_id=deal.unit_id,
        contact_id=deal.contact_id,
        salesperson_id=current_user.id,
        original_price=original_price,
        quoted_price=quoted_price,
        discount_amount=discount_amount,
        discount_percent=discount_percent,
        offer_price=offer_price,
        discount_status=discount_status,
        is_anomaly=is_anomaly,
        anomaly_reason=anomaly_reason,
        payment_plan_type=payment_plan
    )

    deal.deal_value = offer_price
    deal.stage = 'negotiation'
    deal.last_stage_change_at = datetime.utcnow()

    db.session.add(negotiation)
    db.session.commit()

    log_audit('submit_negotiation', 'Deal', deal.id, new_values={'offer_price': offer_price, 'discount': discount_percent, 'status': discount_status})
    
    if is_anomaly:
        flash(f"Offer submitted. ⚠️ {anomaly_reason}", "warning")
    else:
        flash("Negotiation terms updated successfully.", "success")

    return redirect(url_for('deal_room.view_deal_room', id=deal.id))

@deal_room_bp.route('/<int:id>/approve-discount', methods=['POST'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager', 'finance')
def approve_discount(id):
    deal = get_tenant_query(Deal).filter_by(id=id).first_or_404()
    neg_id = request.form.get('negotiation_id', type=int)
    action = request.form.get('action') # approve, reject
    manager_notes = request.form.get('manager_notes', '').strip()

    negotiation = Negotiation.query.get_or_404(neg_id)
    if negotiation.deal_id != deal.id:
        flash("Invalid negotiation record.", "error")
        return redirect(url_for('deal_room.view_deal_room', id=deal.id))

    if action == 'approve':
        negotiation.discount_status = 'approved'
        negotiation.approval_manager_id = current_user.id
        negotiation.manager_notes = manager_notes or "Discount approved by sales management."
        flash(f"Discount of ₹{negotiation.discount_amount:,.0f} ({negotiation.discount_percent:.1f}%) APPROVED.", "success")
    else:
        negotiation.discount_status = 'rejected'
        negotiation.approval_manager_id = current_user.id
        negotiation.manager_notes = manager_notes or "Discount rejected. Stick to base price."
        flash("Discount request rejected.", "error")

    db.session.commit()
    log_audit('discount_approval', 'Negotiation', negotiation.id, new_values={'status': negotiation.discount_status, 'manager': current_user.full_name})
    return redirect(url_for('deal_room.view_deal_room', id=deal.id))

@deal_room_bp.route('/<int:id>/create-booking', methods=['POST'])
@deal_room_bp.route('/<int:id>/book', methods=['POST'])
@login_required
def create_booking_from_deal(id):
    deal = get_tenant_query(Deal).filter_by(id=id).first_or_404()
    
    if not deal.unit_id:
        flash("Cannot create booking without a selected inventory unit.", "error")
        return redirect(url_for('deal_room.view_deal_room', id=deal.id))

    token_amount = request.form.get('token_amount', type=float) or 100000.00
    payment_plan = request.form.get('payment_plan_name', 'Construction Linked Plan (CLP)')
    cp_id = request.form.get('channel_partner_id', type=int) or None
    agreement_value = float(deal.deal_value)

    # Generate unique booking number (e.g. BK-2026-8891)
    booking_no = f"BK-{datetime.utcnow().year}-{str(uuid.uuid4().hex[:6]).upper()}"

    booking = Booking(
        organization_id=current_user.organization_id,
        deal_id=deal.id,
        unit_id=deal.unit_id,
        contact_id=deal.contact_id,
        salesperson_id=deal.salesperson_id or current_user.id,
        channel_partner_id=cp_id,
        booking_number=booking_no,
        booking_date=datetime.utcnow().date(),
        total_agreement_value=agreement_value,
        booking_token_amount=token_amount,
        status='confirmed',
        payment_plan_name=payment_plan
    )

    # Update Unit Status to Booked
    unit = deal.unit
    unit.status = 'booked'
    unit.hold_by_contact_id = deal.contact_id

    # Update Deal & Contact to Booking / Won
    deal.stage = 'booking'
    deal.probability_percent = 95
    if deal.contact:
        deal.contact.lifecycle_stage = 'booking'

    db.session.add(booking)
    db.session.flush() # Populate booking.id

    # Generate Milestone Payment Schedules
    now_date = datetime.utcnow().date()
    milestones = [
        ("Booking Token (Received)", now_date, token_amount, token_amount, 'received'),
        ("10% Agreement Signing", now_date + timedelta(days=21), agreement_value * 0.10 - token_amount, 0.0, 'upcoming'),
        ("Plinth Level Completion (20%)", now_date + timedelta(days=90), agreement_value * 0.20, 0.0, 'pending'),
        ("Structure / 5th Slab (20%)", now_date + timedelta(days=180), agreement_value * 0.20, 0.0, 'pending'),
        ("Finishing & Brickwork (25%)", now_date + timedelta(days=270), agreement_value * 0.25, 0.0, 'pending'),
        ("Possession & Key Handover (25%)", now_date + timedelta(days=365), agreement_value * 0.25, 0.0, 'pending'),
    ]

    for name, due_d, amt, paid_amt, stat in milestones:
        ps = PaymentSchedule(
            booking_id=booking.id,
            milestone_name=name,
            due_date=due_d,
            amount=amt,
            paid_amount=paid_amt,
            status=stat,
            receipt_number=f"RCP-{str(uuid.uuid4().hex[:6]).upper()}" if paid_amt > 0 else None,
            payment_date=now_date if paid_amt > 0 else None,
            payment_method='bank_transfer' if paid_amt > 0 else None
        )
        db.session.add(ps)

    db.session.commit()
    log_audit('booking_created', 'Booking', booking.id, new_values={'booking_number': booking_no, 'value': agreement_value, 'unit': unit.unit_number})
    flash(f"🎉 Official Booking {booking_no} Confirmed! Payment milestone schedule generated.", "success")
    return redirect(url_for('bookings.view_booking', id=booking.id))
