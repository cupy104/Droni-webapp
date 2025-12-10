"""
Authentication module - Decoratori e helper per autenticazione
"""

from functools import wraps
from flask import session, jsonify
import logging

logger = logging.getLogger(__name__)

def login_required(f):
    """Decoratore che richiede login"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user' not in session:
            return jsonify({'error': 'Autenticazione richiesta'}), 401
        return f(*args, **kwargs)
    return decorated

def role_required(required_role):
    """Decoratore che richiede un ruolo specifico"""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user' not in session:
                return jsonify({'error': 'Autenticazione richiesta'}), 401
            
            user_role = session.get('user', {}).get('role')
            if user_role != required_role:
                return jsonify({'error': 'Accesso negato'}), 403
            
            return f(*args, **kwargs)
        return decorated
    return decorator

def login_user(user_data):
    """Salva dati utente in sessione"""
    session['user'] = {
        'id': user_data['id'],
        'name': user_data['name'],
        'email': user_data['email'],
        'role': user_data['role']
    }
    session.permanent = True
    logger.info(f"Login utente: {user_data['email']}")

def logout_user():
    """Rimuove dati utente dalla sessione"""
    if 'user' in session:
        email = session['user'].get('email')
        session.pop('user', None)
        logger.info(f"Logout utente: {email}")

def current_user():
    """Restituisce l'utente corrente"""
    return session.get('user')