from app import create_app
from app.extensions import db
from app.models import User, Contact, Activity, Property, PropertyImage, PropertyInterest, Transaction, Task

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Contact': Contact,
        'Activity': Activity,
        'Property': Property,
        'PropertyImage': PropertyImage,
        'PropertyInterest': PropertyInterest,
        'Transaction': Transaction,
        'Task': Task
    }

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
