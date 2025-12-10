"""
PROGETTO: Sistema Gestione Consegne Droni
Entry point Flask con blueprints, CORS e session config
"""

from flask import Flask, session, request, jsonify
from flask_cors import CORS
from datetime import timedelta
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import blueprints
from routes import web
from api import api_bp

# Inizializza Flask app
app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SESSION_COOKIE_SECURE'] = os.getenv('FLASK_ENV') != 'development'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

# CORS Configuration
CORS(app, origins=['http://localhost:5000', 'http://127.0.0.1:5000', '0.0.0.0:5000'], 
     supports_credentials=True)

# Security Headers
@app.after_request
def security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response

# Register blueprints
app.register_blueprint(web, url_prefix='')
app.register_blueprint(api_bp, url_prefix='/api')

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint non trovato'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Errore interno del server'}), 500

if __name__ == '__main__':
    # Avvio server accessibile da rete locale
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=os.getenv('FLASK_ENV') == 'development'
    )