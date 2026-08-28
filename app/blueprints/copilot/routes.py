from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.models import Contact, Project, InventoryUnit, SiteVisit, Deal, Booking, User
from app.services.auth_guard import get_tenant_query
from app.services.ai import query_sales_copilot

copilot_bp = Blueprint('copilot', __name__)

@copilot_bp.route('/', methods=['GET'])
@login_required
def console():
    return render_template('copilot/console.html')

@copilot_bp.route('/chat', methods=['POST'])
@login_required
def chat():
    data = request.get_json() if request.is_json else request.form
    query_text = data.get('query', '').strip()

    if not query_text:
        return jsonify({'answer': 'Please enter a valid sales question.', 'items_count': 0})

    # Fetch live CRM datasets
    contacts = get_tenant_query(Contact).all()
    projects = get_tenant_query(Project).all()
    units = get_tenant_query(InventoryUnit).all()
    site_visits = get_tenant_query(SiteVisit).all()
    deals = get_tenant_query(Deal).all()
    bookings = get_tenant_query(Booking).all()
    users = get_tenant_query(User).all()

    # Process query
    result = query_sales_copilot(query_text, contacts, projects, units, site_visits, deals, bookings, users)
    if 'status' not in result:
        result['status'] = 'success'
    return jsonify(result)
