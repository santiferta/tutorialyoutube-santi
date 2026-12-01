from flask import Flask, jsonify, redirect, url_for, request
from routes.products import products_bp

app = Flask(__name__)
app.register_blueprint(products_bp)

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