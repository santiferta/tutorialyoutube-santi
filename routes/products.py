from flask import Blueprint, render_template, request, redirect, url_for, flash
from bson.objectid import ObjectId
import database as dbase
from product import Product
from decorators import staff_required

products_bp = Blueprint('products', __name__, url_prefix='/products')
db = dbase.dbConnection()

@products_bp.route('/', methods=['GET'])
def list_products():
    products = db['products']
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    sort_by = request.args.get('sort', '').strip()

    query = {}
    if search:
        query['name'] = {'$regex': search, '$options': 'i'}
    if category:
        query['category'] = category

    products_received = list(products.find(query))

    if sort_by == 'price_asc':
        products_received.sort(key=lambda x: float(x.get('price', 0)))
    elif sort_by == 'price_desc':
        products_received.sort(key=lambda x: float(x.get('price', 0)), reverse=True)
    elif sort_by == 'stock_asc':
        products_received.sort(key=lambda x: int(x.get('quantity', 0)))

    all_products = list(products.find())
    stats = {
        'total_products': len(all_products),
        'total_stock': sum(int(p.get('quantity', 0)) for p in all_products),
        'total_value': round(sum(float(p.get('price', 0)) * int(p.get('quantity', 0)) for p in all_products), 2),
        'low_stock_count': sum(1 for p in all_products if int(p.get('quantity', 0)) <= 5)
    }

    return render_template(
        'products/index.html',
        products=products_received,
        search=search,
        selected_category=category,
        selected_sort=sort_by,
        stats=stats
    )

@products_bp.route('/new', methods=['GET', 'POST'])
@staff_required
def new_product():
    if request.method == 'POST':
        products = db['products']
        name = request.form.get('name', '').strip()
        price = request.form.get('price', '0').strip()
        quantity = request.form.get('quantity', '0').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        image = request.form.get('image', '').strip() or 'https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=600&q=80'

        if name and price and quantity and category:
            product = Product(name, price, quantity, category, description, image)
            products.insert_one(product.toDBCollection())
            flash(f'Producto "{name}" publicado en la tienda.', 'success')
            return redirect(url_for('products.list_products'))
        else:
            flash('Completa todos los campos obligatorios.', 'danger')

    return render_template('products/new.html')

@products_bp.route('/<string:product_id>', methods=['GET'])
def detail(product_id):
    products = db['products']
    product = products.find_one({'_id': ObjectId(product_id)})
    if not product:
        flash('El producto solicitado no existe.', 'warning')
        return redirect(url_for('products.list_products'))
    return render_template('products/detail.html', product=product)

@products_bp.route('/edit/<string:product_id>', methods=['GET', 'POST'])
@staff_required
def edit(product_id):
    products = db['products']
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        price = request.form.get('price', '0').strip()
        quantity = request.form.get('quantity', '0').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        image = request.form.get('image', '').strip() or 'https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=600&q=80'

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
            flash(f'Producto "{name}" actualizado correctamente.', 'info')
            return redirect(url_for('products.list_products'))

    product = products.find_one({'_id': ObjectId(product_id)})
    return render_template('products/edit.html', product=product)

@products_bp.route('/delete/<string:product_id>', methods=['POST'])
@staff_required
def delete(product_id):
    products = db['products']
    product = products.find_one({'_id': ObjectId(product_id)})
    name = product.get('name', 'Producto') if product else 'Producto'
    products.delete_one({'_id': ObjectId(product_id)})
    flash(f'Producto "{name}" eliminado del catálogo.', 'danger')
    return redirect(url_for('products.list_products'))