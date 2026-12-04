from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from bson.objectid import ObjectId
import database as dbase
from decorators import login_required, staff_required

cart_bp = Blueprint('cart', __name__, url_prefix='/cart')
db = dbase.dbConnection()

@cart_bp.route('/')
@login_required
def view_cart():
    cart = session.get('cart', {})
    items = []
    total = 0.0

    for prod_id, qty in list(cart.items()):
        product = db['products'].find_one({'_id': ObjectId(prod_id)})
        if product:
            price = float(product.get('price', 0))
            stock = int(product.get('quantity', 0))
            qty = min(int(qty), stock) if stock > 0 else 0
            if qty > 0:
                subtotal = round(price * qty, 2)
                total += subtotal
                items.append({
                    'id': prod_id,
                    'name': product['name'],
                    'category': product.get('category', 'General'),
                    'image': product.get('image'),
                    'price': price,
                    'quantity': qty,
                    'stock': stock,
                    'subtotal': subtotal
                })

    return render_template('cart/index.html', items=items, total=round(total, 2))

@cart_bp.route('/add/<string:product_id>', methods=['POST'])
@login_required
def add_to_cart(product_id):
    if session.get('role') == 'staff':
        flash('El modo Staff gestiona inventario. Inicia sesión como Cliente para comprar.', 'warning')
        return redirect(url_for('products.list_products'))

    product = db['products'].find_one({'_id': ObjectId(product_id)})
    if not product:
        flash('Producto no encontrado.', 'danger')
        return redirect(url_for('products.list_products'))

    stock = int(product.get('quantity', 0))
    if stock <= 0:
        flash('Este producto está agotado.', 'warning')
        return redirect(url_for('products.list_products'))

    cart = session.get('cart', {})
    current_qty = int(cart.get(product_id, 0))
    try:
        add_qty = max(1, int(request.form.get('quantity', 1)))
    except ValueError:
        add_qty = 1

    if current_qty + add_qty > stock:
        cart[product_id] = stock
        flash(f'Stock máximo alcanzado para "{product["name"]}" ({stock} disponibles).', 'warning')
    else:
        cart[product_id] = current_qty + add_qty
        flash(f'Agregaste {add_qty}x "{product["name"]}" al carrito.', 'success')

    session['cart'] = cart
    session.modified = True
    return redirect(request.referrer or url_for('products.list_products'))

@cart_bp.route('/update/<string:product_id>', methods=['POST'])
@login_required
def update_cart(product_id):
    product = db['products'].find_one({'_id': ObjectId(product_id)})
    if not product:
        return redirect(url_for('cart.view_cart'))

    stock = int(product.get('quantity', 0))
    cart = session.get('cart', {})
    try:
        new_qty = int(request.form.get('quantity', 1))
    except ValueError:
        new_qty = 1

    if new_qty <= 0:
        cart.pop(product_id, None)
        flash('Producto quitado del carrito.', 'info')
    elif new_qty > stock:
        cart[product_id] = stock
        flash(f'Solo hay {stock} unidades disponibles de "{product["name"]}".', 'warning')
    else:
        cart[product_id] = new_qty

    session['cart'] = cart
    session.modified = True
    return redirect(url_for('cart.view_cart'))

@cart_bp.route('/remove/<string:product_id>', methods=['POST'])
@login_required
def remove_from_cart(product_id):
    cart = session.get('cart', {})
    if product_id in cart:
        del cart[product_id]
        session['cart'] = cart
        session.modified = True
        flash('Producto eliminado del carrito.', 'info')
    return redirect(url_for('cart.view_cart'))

@cart_bp.route('/checkout', methods=['POST'])
@login_required
def checkout():
    cart = session.get('cart', {})
    if not cart:
        flash('Tu carrito está vacío.', 'warning')
        return redirect(url_for('products.list_products'))

    order_items = []
    total = 0.0

    for prod_id, qty in cart.items():
        product = db['products'].find_one({'_id': ObjectId(prod_id)})
        if product:
            stock = int(product.get('quantity', 0))
            qty = int(qty)
            if stock >= qty and qty > 0:
                price = float(product.get('price', 0))
                subtotal = round(price * qty, 2)
                total += subtotal
                order_items.append({
                    'product_id': prod_id,
                    'name': product['name'],
                    'price': price,
                    'quantity': qty,
                    'subtotal': subtotal
                })
                db['products'].update_one(
                    {'_id': ObjectId(prod_id)},
                    {'$set': {'quantity': stock - qty}}
                )

    if order_items:
        db['orders'].insert_one({
            'customer_name': session.get('user_name', 'Cliente'),
            'user_id': session.get('user_id'),
            'items': order_items,
            'total': round(total, 2),
            'created_at': datetime.now().strftime('%d/%m/%Y %H:%M')
        })
        session['cart'] = {}
        session.modified = True
        flash(f'¡Compra confirmada por Bs. {total:.2f}! El stock en tienda se ha actualizado.', 'success')

    return redirect(url_for('products.list_products'))

@cart_bp.route('/orders')
@staff_required
def list_orders():
    orders = list(db['orders'].find().sort('_id', -1))
    return render_template('cart/orders.html', orders=orders)