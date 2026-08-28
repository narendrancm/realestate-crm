import os
from flask import Flask, render_template, redirect, url_for, request, Response
from app.config import DevConfig, ProdConfig, TestConfig
from app.extensions import db, migrate, login_manager
from app.models import User, Organization

def create_app(config_class=DevConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Reverse proxy middleware for Vercel/Cloud deployment
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Production Security Headers & SEO Protection Middleware
    @app.after_request
    def set_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'SAMEORIGIN'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        
        # CSP allowing Tailwind, Lucide, Chart.js, Unsplash CDN images, Google Fonts
        response.headers['Content-Security-Policy'] = (
            "default-src 'self' https: data: 'unsafe-inline' 'unsafe-eval'; "
            "img-src 'self' https: data: blob:; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.tailwindcss.com https://unpkg.com https://cdn.jsdelivr.net; "
            "connect-src 'self' https:;"
        )
        
        # SEO: Prevent private CRM dashboard/lead routes from being indexed
        if request.path.startswith(('/dashboard', '/leads', '/contacts', '/inventory', '/site-visits', '/pipeline', '/deal-room', '/bookings', '/copilot', '/reports', '/team', '/tasks')):
            response.headers['X-Robots-Tag'] = 'noindex, nofollow'
            
        return response

    # Auto-initialize database tables and seed baseline data
    with app.app_context():
        try:
            db.create_all()
            from app.services.seeder import seed_if_empty
            seed_if_empty()
        except Exception as e:
            app.logger.warning(f"Database table create check notice: {e}")

    # Register Blueprints
    from app.blueprints.auth.routes import auth_bp
    from app.blueprints.dashboard.routes import dashboard_bp
    from app.blueprints.leads.routes import leads_bp
    from app.blueprints.inventory.routes import inventory_bp
    from app.blueprints.site_visits.routes import site_visits_bp
    from app.blueprints.pipeline.routes import pipeline_bp
    from app.blueprints.deal_room.routes import deal_room_bp
    from app.blueprints.bookings.routes import bookings_bp
    from app.blueprints.copilot.routes import copilot_bp
    from app.blueprints.reports.routes import reports_bp
    from app.blueprints.channel_partners.routes import channel_partners_bp
    from app.blueprints.team.routes import team_bp
    from app.blueprints.tasks.routes import tasks_bp
    from app.blueprints.legal.routes import legal_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
    app.register_blueprint(leads_bp, url_prefix='/leads')
    app.register_blueprint(inventory_bp, url_prefix='/inventory')
    app.register_blueprint(site_visits_bp, url_prefix='/site-visits')
    app.register_blueprint(pipeline_bp, url_prefix='/pipeline')
    app.register_blueprint(deal_room_bp, url_prefix='/deal-room')
    app.register_blueprint(bookings_bp, url_prefix='/bookings')
    app.register_blueprint(copilot_bp, url_prefix='/copilot')
    app.register_blueprint(reports_bp, url_prefix='/reports')
    app.register_blueprint(channel_partners_bp, url_prefix='/channel-partners')
    app.register_blueprint(team_bp, url_prefix='/team')
    app.register_blueprint(tasks_bp, url_prefix='/tasks')
    app.register_blueprint(legal_bp, url_prefix='/legal')

    # Backwards compatibility redirects
    @app.route('/contacts', defaults={'path': ''})
    @app.route('/contacts/<path:path>')
    def contacts_legacy_redirect(path):
        return redirect(f'/leads/{path}' if path else '/leads/')

    @app.route('/properties', defaults={'path': ''})
    @app.route('/properties/<path:path>')
    def properties_legacy_redirect(path):
        return redirect(f'/inventory/{path}' if path else '/inventory/')

    @app.route('/transactions', defaults={'path': ''})
    @app.route('/transactions/<path:path>')
    def transactions_legacy_redirect(path):
        return redirect(f'/pipeline/{path}' if path else '/pipeline/')

    # Root redirect
    @app.route('/')
    def index():
        return redirect(url_for('dashboard.index'))

    # Public Robots.txt
    @app.route('/robots.txt')
    def robots_txt():
        content = "User-agent: *\nDisallow: /dashboard/\nDisallow: /leads/\nDisallow: /contacts/\nDisallow: /inventory/\nDisallow: /pipeline/\nDisallow: /deal-room/\nDisallow: /bookings/\nDisallow: /reports/\nAllow: /legal/\nAllow: /auth/\n"
        return Response(content, mimetype='text/plain')

    return app
