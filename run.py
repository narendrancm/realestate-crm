from app import create_app
from app.extensions import db
from app.models import (
    Organization, User, Project, Building, Floor, InventoryUnit,
    Contact, SiteVisit, Deal, Negotiation, Booking, PaymentSchedule,
    ChannelPartner, Commission, Communication, Task, Activity, AuditLog
)

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'Organization': Organization,
        'User': User,
        'Project': Project,
        'Building': Building,
        'Floor': Floor,
        'InventoryUnit': InventoryUnit,
        'Contact': Contact,
        'SiteVisit': SiteVisit,
        'Deal': Deal,
        'Negotiation': Negotiation,
        'Booking': Booking,
        'PaymentSchedule': PaymentSchedule,
        'ChannelPartner': ChannelPartner,
        'Commission': Commission,
        'Communication': Communication,
        'Task': Task,
        'Activity': Activity,
        'AuditLog': AuditLog
    }

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
