import os
import sys

# Ensure project root is in Python sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from app.config import ProdConfig, DevConfig

is_prod = os.environ.get('FLASK_ENV') == 'production' or bool(os.environ.get('VERCEL'))
config_class = ProdConfig if is_prod else DevConfig

app = create_app(config_class)

# Vercel serverless function entrypoint
# The WSGI application instance is 'app'
