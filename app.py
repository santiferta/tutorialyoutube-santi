from flask import Flask, jsonify, redirect, url_for, request, session
from routes.products import products_bp
from routes.auth import auth_bp
from routes.cart import cart_bp

app = Flask(__name__)
app.secret_key = 'supermercado_secret_key_pro'

app.register_blueprint(products_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(cart_bp)

@app.context_processor
def inject_cart_count():
    cart = session.get('cart', {})
    count = sum(int(q) for q in cart.values()) if isinstance(cart, dict) else 0
    return dict(cart_count=count)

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