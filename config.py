"""
Configuration module - Carica variabili da .env
"""

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Classe configurazione principale"""
    
    # Flask Config
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('FLASK_ENV') == 'development'
    TESTING = os.getenv('FLASK_ENV') == 'testing'
    
    # Database Config - MySQL Aiven
    DB_CONFIG = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': int(os.getenv('DB_PORT', 3306)),
        'user': os.getenv('DB_USER', 'root'),
        'password': os.getenv('DB_PASSWORD', ''),
        'database': os.getenv('DB_NAME', 'droni_db'),
        'autocommit': True
    }
    
    # CORS Configuration
    CORS_ORIGINS = [
        'http://localhost:5000',
        'http://127.0.0.1:5000',
        '0.0.0.0:5000'
    ]
    
    # Session Config
    PERMANENT_SESSION_LIFETIME = 604800  # 7 days in seconds
    SESSION_COOKIE_SECURE = not DEBUG
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'