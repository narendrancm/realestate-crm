from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.transaction import Transaction
from app.models.property import Property
from app.models.contact import Contact
from app.models.user import User

transactions_bp = Blueprint('transactions', __name__)

STAGES = [
    'offer_submitted', 'offer_accepted', 'under_contract', 
    'inspection', 'appraisal', 'financing', 'clear_to_close', 'closed', 'fell_through'
]

def get_scoped_transactions_query():
    query = Transaction.query
    if current_user.role == 'agent':
        query = query.filter(
            (Transaction.listing_agent_id == current_user.id) |
            (Transaction.buyer_agent_id == current_user.id)
        )
    return query

@transactions_bp.route('/', methods=['GET'])
@login_required
def list_transactions():
    query = get_scoped_transactions_query()
    stage_filter = request.args.get('stage')

    if stage_filter:
        query = query.filter(Transaction.stage == stage_filter)

    transactions = query.order_by(Transaction.updated_at.desc()).all()
    properties = Property.query.all()
    contacts = Contact.query.all()
    agents = User.query.filter_by(is_active=True).all()

    return render_template('transactions/list.html', transactions=transactions, stages=STAGES, properties=properties, contacts=contacts, agents=agents)

@transactions_bp.route('/new', methods=['POST'])
@login_required
def create_transaction():
    property_id = request.form.get('property_id', type=int)
    buyer_contact_id = request.form.get('buyer_contact_id', type=int)
    seller_contact_id = request.form.get('seller_contact_id', type=int)
    listing_agent_id = request.form.get('listing_agent_id', type=int)
    buyer_agent_id = request.form.get('buyer_agent_id', type=int) or current_user.id
    offer_price = request.form.get('offer_price', type=float)
    stage = request.form.get('stage', 'offer_submitted')

    if not property_id or not buyer_contact_id or not seller_contact_id or not listing_agent_id:
        flash('Property, Buyer, Seller, and Listing Agent are required to start a transaction pipeline.', 'error')
        return redirect(url_for('transactions.list_transactions'))

    tx = Transaction(
        property_id=property_id,
        buyer_contact_id=buyer_contact_id,
        seller_contact_id=seller_contact_id,
        listing_agent_id=listing_agent_id,
        buyer_agent_id=buyer_agent_id,
        offer_price=offer_price,
        stage=stage
    )

    db.session.add(tx)
    db.session.commit()
    flash(f'Transaction #{tx.id} pipeline created successfully.', 'success')
    return redirect(url_for('transactions.view_transaction', id=tx.id))

@transactions_bp.route('/<int:id>', methods=['GET'])
@login_required
def view_transaction(id):
    tx = get_scoped_transactions_query().filter_by(id=id).first_or_404()
    return render_template('transactions/detail.html', transaction=tx, stages=STAGES)

@transactions_bp.route('/<int:id>/stage', methods=['POST'])
@login_required
def update_stage(id):
    tx = get_scoped_transactions_query().filter_by(id=id).first_or_404()
    new_stage = request.form.get('stage')

    if new_stage in STAGES:
        tx.stage = new_stage
        if new_stage == 'closed' and not tx.closing_date:
            tx.closing_date = datetime.utcnow().date()
        db.session.commit()
        flash(f'Transaction stage updated to {new_stage.replace("_", " ").title()}', 'success')

    if request.headers.get('HX-Request'):
        return render_template('transactions/_stage_pipeline.html', transaction=tx, stages=STAGES)

    return redirect(url_for('transactions.view_transaction', id=tx.id))
