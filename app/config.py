import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '../.env'))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'apex-super-secure-production-key-998822'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    DATABASE_URL = os.environ.get('DATABASE_URL')
    if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
    
    # In development or testing without an active PostgreSQL, fallback to SQLite
    SQLALCHEMY_DATABASE_URI = DATABASE_URL or f"sqlite:///{os.path.join(basedir, '../crm.db')}"
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

class DevConfig(Config):
    DEBUG = True
    # If DATABASE_URL is localhost and not forced, default to SQLite for instant local dev
    if not os.environ.get('FORCE_POSTGRES') and (not Config.DATABASE_URL or 'localhost' in str(Config.DATABASE_URL)):
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(basedir, '../crm.db')}"

class TestConfig(Config):
    TESTING = True
    DEBUG = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"

class ProdConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

