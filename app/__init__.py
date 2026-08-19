import os
from flask import Flask, render_template, redirect, url_for
from app.config import DevConfig, ProdConfig
from app.extensions import db, migrate, login_manager
from app.models.user import User

def create_app(config_class=DevConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Auto-initialize database tables & seed initial accounts if missing
    with app.app_context():
        try:
            db.create_all()
            if not User.query.filter_by(email='admin@apex.com').first():
                admin = User(
                    first_name="Alexandra",
                    last_name="Vance",
                    email="admin@apex.com",
                    role="admin",
                    phone="555-0100"
                )
                admin.set_password("AdminPass123!")

                agent = User(
                    first_name="Marcus",
                    last_name="Sterling",
                    email="marcus@apex.com",
                    role="agent",
                    phone="555-0199"
                )
                agent.set_password("AgentPass123!")

                db.session.add_all([admin, agent])
                db.session.commit()
        except Exception as e:
            app.logger.warning(f"Database auto-init warning: {e}")

    # Register Blueprints

    from app.blueprints.auth.routes import auth_bp
    from app.blueprints.contacts.routes import contacts_bp
    from app.blueprints.properties.routes import properties_bp
    from app.blueprints.transactions.routes import transactions_bp
    from app.blueprints.tasks.routes import tasks_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(contacts_bp, url_prefix='/contacts')
    app.register_blueprint(properties_bp, url_prefix='/properties')
    app.register_blueprint(transactions_bp, url_prefix='/transactions')
    app.register_blueprint(tasks_bp, url_prefix='/tasks')

    # Main dashboard route
    @app.route('/')
    def index():
        return redirect(url_for('tasks.dashboard'))

    return app
