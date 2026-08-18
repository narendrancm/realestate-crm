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
