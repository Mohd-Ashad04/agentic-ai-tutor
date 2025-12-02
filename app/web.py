
from flask import Blueprint, render_template

web_bp = Blueprint('web', __name__)

@web_bp.route('/')
def index():
    return render_template('index.html')

@web_bp.route('/session/<session_id>')
def session_view(session_id):
    return render_template('session.html', session_id=session_id)
