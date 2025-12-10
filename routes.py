"""
Routes module - Blueprint per pagine HTML
"""

from flask import Blueprint, render_template, session
from auth import login_required, role_required, current_user

web = Blueprint('web', __name__)

@web.route('/')
def home():
    """Homepage pubblica/landing page"""
    user = current_user()
    return render_template('index.html', user=user)

@web.route('/login')
def login():
    """Pagina login"""
    user = current_user()
    if user:
        # Se già loggato, redirect alla dashboard appropriata
        if user['role'] == 'admin':
            from flask import redirect
            return redirect('/admin')
        else:
            from flask import redirect
            return redirect('/customer')
    return render_template('login.html')

@web.route('/register')
def register():
    """Pagina registrazione"""
    user = current_user()
    if user:
        from flask import redirect
        return redirect('/customer')
    return render_template('register.html')

@web.route('/customer')
@login_required
@role_required('customer')
def customer():
    """Dashboard cliente - PROTETTA per ruolo 'customer'"""
    user = current_user()
    return render_template('customer.html', user=user)

@web.route('/admin')
@login_required
@role_required('admin')
def admin():
    """Dashboard admin - PROTETTA per ruolo 'admin'"""
    user = current_user()
    return render_template('admin.html', user=user)