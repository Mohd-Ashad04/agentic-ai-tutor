
from flask import Flask
from .api import api_bp
from .web import web_bp

def create_app():
    app = Flask(__name__, static_folder='static', template_folder='templates')
    app.config.from_mapping({"SECRET_KEY": "dev-key"})
    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(web_bp)
    return app

app = create_app()
