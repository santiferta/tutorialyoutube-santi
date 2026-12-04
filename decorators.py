from functools import wraps
from flask import session, redirect, url_for, flash

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Inicia sesión para continuar.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def staff_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Inicia sesión como Staff para acceder.', 'warning')
            return redirect(url_for('auth.login'))
        if session.get('role') != 'staff':
            flash('Acceso denegado: esta sección es exclusiva para el personal (Staff).', 'danger')
            return redirect(url_for('products.list_products'))
        return f(*args, **kwargs)
    return decorated_function