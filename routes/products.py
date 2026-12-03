from flask import Blueprint, render_template, request, redirect, url_for
from bson.objectid import ObjectId
import database as dbase
from product import Product

products_bp = Blueprint('products', __name__, url_prefix='/products')
db = dbase.dbConnection()

# HU-02 + HU-05: Listado con búsqueda por nombre y filtro por categoría
@products_bp.route('/', methods=['GET'])
def list_products():
    products = db['products']
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()

    query = {}
    if search:
        query['name'] = {'$regex': search, '$options': 'i'}
    if category:
        query['category'] = category

    products_received = list(products.find(query))
    return render_template(
        'products/index.html',
        products=products_received,
        search=search,
        selected_category=category
    )

# HU-03: Registro de nuevo producto
@products_bp.route('/new', methods=['GET', 'POST'])
def new_product():
    if request.method == 'POST':
        products = db['products']
        name = request.form.get('name')
        price = request.form.get('price')
        quantity = request.form.get('quantity')
        category = request.form.get('category')
        description = request.form.get('description')
        image = request.form.get('image') or 'https://via.placeholder.com/300x200?text=Sin+Imagen'

        if name and price and quantity and category:
            product = Product(name, price, quantity, category, description, image)
            products.insert_one(product.toDBCollection())
            return redirect(url_for('products.list_products'))

    return render_template('products/new.html')

# HU-06: Vista de detalle individual del producto
@products_bp.route('/<string:product_id>', methods=['GET'])
def detail(product_id):
    products = db['products']
    product = products.find_one({'_id': ObjectId(product_id)})
    return render_template('products/detail.html', product=product)

# HU-04: Edición completa de producto por ObjectId
@products_bp.route('/edit/<string:product_id>', methods=['GET', 'POST'])
def edit(product_id):
    products = db['products']
    if request.method == 'POST':
        name = request.form.get('name')
        price = request.form.get('price')
        quantity = request.form.get('quantity')
        category = request.form.get('category')
        description = request.form.get('description')
        image = request.form.get('image') or 'https://via.placeholder.com/300x200?text=Sin+Imagen'

        if name and price and quantity and category:
            products.update_one(
                {'_id': ObjectId(product_id)},
                {'$set': {
                    'name': name,
                    'price': price,
                    'quantity': quantity,
                    'category': category,
                    'description': description,
                    'image': image
                }}
            )
            return redirect(url_for('products.list_products'))

    product = products.find_one({'_id': ObjectId(product_id)})
    return render_template('products/edit.html', product=product)

# Eliminar producto por ObjectId
@products_bp.route('/delete/<string:product_id>')
def delete(product_id):
    products = db['products']
    products.delete_one({'_id': ObjectId(product_id)})
    return redirect(url_for('products.list_products'))