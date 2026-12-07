from flask import Flask, jsonify, redirect, url_for, request, session
from routes.products import products_bp
from routes.auth import auth_bp
from routes.cart import cart_bp
import database as dbase

app = Flask(__name__)
app.secret_key = 'supermercado_secret_key_pro'
db = dbase.dbConnection()

app.register_blueprint(products_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(cart_bp)

@app.context_processor
def inject_global_counters():
    user_id = session.get('user_id')
    role = session.get('role')
    cart_count = 0
    unread_notifs = 0

    if user_id and role == 'cliente':
        user_cart = db['carts'].find_one({'user_id': user_id})
        items = user_cart.get('items', {}) if user_cart else {}
        cart_count = sum(int(q) for q in items.values())
    elif role == 'staff':
        unread_notifs = db['notifications'].count_documents({'target_role': 'staff', 'read': False})

    return dict(cart_count=cart_count, unread_notifs=unread_notifs)

@app.route('/')
def home():
    return redirect(url_for('products.list_products'))

@app.errorhandler(404)
def notFound(error=None):
    message = {
        'message': 'No encontrado ' + request.url,
        'status': '404 Not Found'
    }
    response = jsonify(message)
    response.status_code = 404
    return response

if __name__ == '__main__':
    app.run(debug=True, port=4000)