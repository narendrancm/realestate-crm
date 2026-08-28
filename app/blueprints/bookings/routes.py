import uuid
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Booking, PaymentSchedule, Contact, Project, InventoryUnit, User, BOOKING_STATUSES, PAYMENT_STATUSES, PAYMENT_METHODS
from app.services.auth_guard import get_tenant_query, log_audit, roles_required

bookings_bp = Blueprint('bookings', __name__)

@bookings_bp.route('/', methods=['GET'])
@login_required
def list_bookings():
    query = get_tenant_query(Booking)

    if current_user.role in ['sales_executive', 'telecaller']:
        query = query.filter(Booking.salesperson_id == current_user.id)

    status_filter = request.args.get('status')
    if status_filter:
        query = query.filter(Booking.status == status_filter)

    bookings = query.order_by(Booking.created_at.desc()).all()
    
    total_booking_revenue = sum(float(b.total_agreement_value) for b in bookings if b.status != 'cancelled')
    total_collected = sum(float(b.total_paid_amount) for b in bookings if b.status != 'cancelled')
    total_outstanding = max(0, total_booking_revenue - total_collected)

    return render_template(
        'bookings/list.html',
        bookings=bookings,
        total_booking_revenue=total_booking_revenue,
        total_collected=total_collected,
        total_outstanding=total_outstanding,
        statuses=BOOKING_STATUSES
    )

@bookings_bp.route('/<int:id>', methods=['GET'])
@login_required
def view_booking(id):
    booking = get_tenant_query(Booking).filter_by(id=id).first_or_404()
    payment_schedules = PaymentSchedule.query.filter_by(booking_id=booking.id).order_by(PaymentSchedule.due_date.asc()).all()

    return render_template(
        'bookings/detail.html',
        booking=booking,
        payment_schedules=payment_schedules,
        payment_methods=PAYMENT_METHODS
    )

@bookings_bp.route('/<int:id>/payments/<int:ps_id>/record', methods=['POST'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager', 'finance')
def record_payment(id, ps_id):
    booking = get_tenant_query(Booking).filter_by(id=id).first_or_404()
    ps = PaymentSchedule.query.filter_by(id=ps_id, booking_id=booking.id).first_or_404()

    paid_amount = request.form.get('paid_amount', type=float) or float(ps.amount)
    payment_method = request.form.get('payment_method', 'bank_transfer')
    tx_ref = request.form.get('transaction_reference', '').strip() or None
    notes = request.form.get('notes', '').strip() or None

    ps.paid_amount = paid_amount
    ps.status = 'received'
    ps.payment_method = payment_method
    ps.transaction_reference = tx_ref
    ps.payment_date = datetime.utcnow().date()
    ps.receipt_number = f"RCP-{str(uuid.uuid4().hex[:8]).upper()}"
    ps.notes = notes

    db.session.commit()
    log_audit('record_payment', 'PaymentSchedule', ps.id, new_values={'amount': paid_amount, 'receipt': ps.receipt_number, 'booking': booking.booking_number})
    flash(f"Payment of ₹{paid_amount:,.0f} recorded. Receipt {ps.receipt_number} generated.", "success")
    return redirect(url_for('bookings.view_booking', id=booking.id))

@bookings_bp.route('/collections', methods=['GET'])
@login_required
@roles_required('super_admin', 'admin', 'sales_manager', 'finance')
def collections_overview():
    now_date = datetime.utcnow().date()
    all_schedules = PaymentSchedule.query.join(Booking).filter(
        Booking.organization_id == current_user.organization_id,
        Booking.status != 'cancelled'
    ).order_by(PaymentSchedule.due_date.asc()).all() if current_user.organization_id else PaymentSchedule.query.all()

    overdue_list = [ps for ps in all_schedules if ps.is_overdue]
    upcoming_list = [ps for ps in all_schedules if ps.status in ['upcoming', 'pending'] and not ps.is_overdue]
    received_list = [ps for ps in all_schedules if ps.status == 'received']

    total_overdue = sum(float(ps.amount - ps.paid_amount) for ps in overdue_list)
    total_upcoming = sum(float(ps.amount - ps.paid_amount) for ps in upcoming_list)
    total_received = sum(float(ps.paid_amount) for ps in received_list)

    return render_template(
        'bookings/collections.html',
        overdue_list=overdue_list,
        upcoming_list=upcoming_list,
        received_list=received_list,
        total_overdue=total_overdue,
        total_upcoming=total_upcoming,
        total_received=total_received
    )
