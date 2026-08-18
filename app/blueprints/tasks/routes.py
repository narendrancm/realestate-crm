from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.extensions import db
from app.models.task import Task
from app.models.contact import Contact
from app.models.property import Property
from app.models.transaction import Transaction
from app.models.user import User

tasks_bp = Blueprint('tasks', __name__)

def get_scoped_tasks_query():
    query = Task.query
    if current_user.role == 'agent':
        query = query.filter(Task.assigned_to_agent_id == current_user.id)
    return query

@tasks_bp.route('/', methods=['GET'])
@login_required
def dashboard():
    query = get_scoped_tasks_query()

    now = datetime.utcnow()
    today_end = now.replace(hour=23, minute=59, second=59)
    week_end = now + timedelta(days=7)

    tasks_due_today = query.filter(Task.due_date <= today_end, Task.status == 'pending').order_by(Task.due_date.asc()).all()
    tasks_this_week = query.filter(Task.due_date > today_end, Task.due_date <= week_end, Task.status == 'pending').order_by(Task.due_date.asc()).all()
    completed_tasks = query.filter(Task.status == 'completed').order_by(Task.created_at.desc()).limit(10).all()
    all_pending = query.filter(Task.status == 'pending').order_by(Task.due_date.asc()).all()

    contacts_count = Contact.query.count() if current_user.role != 'agent' else Contact.query.filter_by(owner_agent_id=current_user.id).count()
    properties_count = Property.query.count() if current_user.role != 'agent' else Property.query.filter_by(listing_agent_id=current_user.id).count()
    active_tx_count = Transaction.query.filter(Transaction.stage != 'closed', Transaction.stage != 'fell_through').count()
    
    contacts = Contact.query.all()
    properties = Property.query.all()
    transactions = Transaction.query.all()
    agents = User.query.filter_by(is_active=True).all()

    return render_template(
        'tasks/dashboard.html',
        tasks_due_today=tasks_due_today,
        tasks_this_week=tasks_this_week,
        all_pending=all_pending,
        completed_tasks=completed_tasks,
        contacts_count=contacts_count,
        properties_count=properties_count,
        active_tx_count=active_tx_count,
        contacts=contacts,
        properties=properties,
        transactions=transactions,
        agents=agents
    )

@tasks_bp.route('/new', methods=['POST'])
@login_required
def create_task():
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip() or None
    due_date_str = request.form.get('due_date')
    assigned_to_agent_id = request.form.get('assigned_to_agent_id', type=int) or current_user.id
    
    related_contact_id = request.form.get('related_contact_id', type=int) or None
    related_property_id = request.form.get('related_property_id', type=int) or None
    related_transaction_id = request.form.get('related_transaction_id', type=int) or None

    due_date = None
    if due_date_str:
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%dT%H:%M')
        except ValueError:
            try:
                due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
            except ValueError:
                pass

    if not title:
        flash('Task title is required.', 'error')
        return redirect(url_for('tasks.dashboard'))

    task = Task(
        title=title,
        description=description,
        due_date=due_date,
        assigned_to_agent_id=assigned_to_agent_id,
        related_contact_id=related_contact_id,
        related_property_id=related_property_id,
        related_transaction_id=related_transaction_id
    )

    db.session.add(task)
    db.session.commit()
    flash(f'Task "{title}" created.', 'success')

    return redirect(url_for('tasks.dashboard'))

@tasks_bp.route('/<int:id>/complete', methods=['POST'])
@login_required
def complete_task(id):
    task = get_scoped_tasks_query().filter_by(id=id).first_or_404()
    task.status = 'completed' if task.status != 'completed' else 'pending'
    db.session.commit()

    if request.headers.get('HX-Request'):
        return render_template('tasks/_task_item.html', task=task)

    return redirect(url_for('tasks.dashboard'))
