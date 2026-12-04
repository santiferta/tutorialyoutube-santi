from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import database as dbase

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')
db = dbase.dbConnection()

def ensure_demo_users():
    """Crea automáticamente los usuarios demo en MongoDB si aún no existen."""
    users = db['users']
    if not users.find_one({'email': 'staff@freshmarket.com'}):
        users.insert_one({
            'name': 'Admin Staff',
            'email': 'staff@freshmarket.com',
            'password': generate_password_hash('123456'),
            'role': 'staff'
        })
    if not users.find_one({'email': 'cliente@freshmarket.com'}):
        users.insert_one({
            'name': 'Cliente Público',
            'email': 'cliente@freshmarket.com',
            'password': generate_password_hash('123456'),
            'role': 'cliente'
        })

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    ensure_demo_users()
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = db['users'].find_one({'email': email})
        if user and check_password_hash(user['password'], password):
            session['user_id'] = str(user['_id'])
            session['user_name'] = user['name']
            session['role'] = user['role']
            session.setdefault('cart', {})
            flash(f'¡Bienvenido, {user["name"]}! Sesión iniciada como {user["role"].upper()}.', 'success')
            return redirect(url_for('products.list_products'))
        else:
            flash('Correo o contraseña incorrectos.', 'danger')

    return render_template('auth/login.html')

@auth_bp.route('/quick-login/<string:role>')
def quick_login(role):
    """Cambio instantáneo de rol para demostración sin reiniciar la app."""
    ensure_demo_users()
    email = 'staff@freshmarket.com' if role == 'staff' else 'cliente@freshmarket.com'
    user = db['users'].find_one({'email': email})
    if user:
        session.clear()
        session['user_id'] = str(user['_id'])
        session['user_name'] = user['name']
        session['role'] = user['role']
        session['cart'] = {}
        flash(f'Cambiaste a modo {user["role"].upper()} ({user["name"]}).', 'info')
    return redirect(url_for('products.list_products'))

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        role = request.form.get('role', 'cliente')

        if role not in ['cliente', 'staff']:
            role = 'cliente'

        if db['users'].find_one({'email': email}):
            flash('Ese correo ya está registrado.', 'warning')
            return redirect(url_for('auth.register'))

        if name and email and password:
            res = db['users'].insert_one({
                'name': name,
                'email': email,
                'password': generate_password_hash(password),
                'role': role
            })
            session['user_id'] = str(res.inserted_id)
            session['user_name'] = name
            session['role'] = role
            session['cart'] = {}
            flash(f'Cuenta creada exitosamente como {role.upper()}.', 'success')
            return redirect(url_for('products.list_products'))

    return render_template('auth/register.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Has cerrado sesión correctamente.', 'info')
    return redirect(url_for('auth.login'))