from flask import Blueprint, render_template

legal_bp = Blueprint('legal', __name__)

@legal_bp.route('/privacy', methods=['GET'])
def privacy():
    return render_template('legal/privacy.html')

@legal_bp.route('/terms', methods=['GET'])
def terms():
    return render_template('legal/terms.html')

@legal_bp.route('/trust', methods=['GET'])
def trust():
    return render_template('legal/trust.html')
