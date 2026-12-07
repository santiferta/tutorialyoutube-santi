from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from bson.objectid import ObjectId
import database as dbase
from decorators import login_required, staff_required

cart_bp = Blueprint('cart', __name__, url_prefix='/cart')
db = dbase.dbConnection()

def get_user_cart_items(user_id):
    doc = db['carts'].find_one({'user_id': user_id})
    return doc.get('items', {}) if doc else {}

def save_user_cart_items(user_id, items):
    db['carts'].update_one(
        {'user_id': user_id},
        {
            '$set': {
                'user_id': user_id,
                'customer_name': session.get('user_name', 'Cliente'),
                'items': items,
                'updated_at': datetime.now().strftime('%d/%m/%Y %H:%M')
            }
        },
        upsert=True
    )

@cart_bp.route('/')
@login_required
def view_cart():
    user_id = session.get('user_id')
    cart = get_user_cart_items(user_id)
    items = []
    total = 0.0
    cleaned_cart = {}

    for prod_id, qty in list(cart.items()):
        product = db['products'].find_one({'_id': ObjectId(prod_id)})
        if product:
            price = float(product.get('price', 0))
            stock = int(product.get('quantity', 0))
            qty = min(int(qty), stock) if stock > 0 else 0
            if qty > 0:
                cleaned_cart[prod_id] = qty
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

    if cleaned_cart != cart:
        save_user_cart_items(user_id, cleaned_cart)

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

    user_id = session.get('user_id')
    cart = get_user_cart_items(user_id)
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
        flash(f'Agregaste {add_qty}x "{product["name"]}" a tu carrito persistente.', 'success')

    save_user_cart_items(user_id, cart)
    return redirect(request.referrer or url_for('products.list_products'))

@cart_bp.route('/update/<string:product_id>', methods=['POST'])
@login_required
def update_cart(product_id):
    product = db['products'].find_one({'_id': ObjectId(product_id)})
    if not product:
        return redirect(url_for('cart.view_cart'))

    user_id = session.get('user_id')
    stock = int(product.get('quantity', 0))
    cart = get_user_cart_items(user_id)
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

    save_user_cart_items(user_id, cart)
    return redirect(url_for('cart.view_cart'))

@cart_bp.route('/remove/<string:product_id>', methods=['POST'])
@login_required
def remove_from_cart(product_id):
    user_id = session.get('user_id')
    cart = get_user_cart_items(user_id)
    if product_id in cart:
        del cart[product_id]
        save_user_cart_items(user_id, cart)
        flash('Producto eliminado del carrito.', 'info')
    return redirect(url_for('cart.view_cart'))

@cart_bp.route('/checkout', methods=['POST'])
@login_required
def checkout():
    user_id = session.get('user_id')
    customer_name = session.get('user_name', 'Cliente')
    cart = get_user_cart_items(user_id)
    if not cart:
        flash('Tu carrito está vacío.', 'warning')
        return redirect(url_for('products.list_products'))

    order_items = []
    total = 0.0
    now_str = datetime.now().strftime('%d/%m/%Y %H:%M')

    for prod_id, qty in cart.items():
        product = db['products'].find_one({'_id': ObjectId(prod_id)})
        if product:
            stock = int(product.get('quantity', 0))
            qty = int(qty)
            if stock >= qty and qty > 0:
                price = float(product.get('price', 0))
                subtotal = round(price * qty, 2)
                total += subtotal
                new_stock = stock - qty
                order_items.append({
                    'product_id': prod_id,
                    'name': product['name'],
                    'category': product.get('category', 'General'),
                    'price': price,
                    'quantity': qty,
                    'subtotal': subtotal
                })
                db['products'].update_one(
                    {'_id': ObjectId(prod_id)},
                    {'$set': {'quantity': new_stock}}
                )

                # Notificación flexible de stock crítico en MongoDB
                if new_stock <= 5:
                    db['notifications'].insert_one({
                        'target_role': 'staff',
                        'type': 'stock_alert',
                        'title': 'Alerta de Reposición',
                        'message': f'"{product["name"]}" quedó con solo {new_stock} unidades en inventario.',
                        'metadata': {'product_id': prod_id, 'remaining_stock': new_stock},
                        'read': False,
                        'created_at': now_str
                    })

    if order_items:
        order_res = db['orders'].insert_one({
            'customer_name': customer_name,
            'user_id': user_id,
            'items': order_items,
            'total': round(total, 2),
            'created_at': now_str
        })

        # Notificación de nueva venta en MongoDB
        db['notifications'].insert_one({
            'target_role': 'staff',
            'type': 'new_sale',
            'title': 'Nueva Venta Registrada',
            'message': f'{customer_name} realizó una compra por Bs. {total:.2f} ({len(order_items)} productos).',
            'metadata': {'order_id': str(order_res.inserted_id), 'total': round(total, 2)},
            'read': False,
            'created_at': now_str
        })

        save_user_cart_items(user_id, {})
        flash(f'¡Compra confirmada por Bs. {total:.2f}! El stock y las notificaciones se actualizaron.', 'success')

    return redirect(url_for('products.list_products'))

@cart_bp.route('/orders')
@staff_required
def list_orders():
    orders = list(db['orders'].find().sort('_id', -1))
    return render_template('cart/orders.html', orders=orders)

@cart_bp.route('/notifications')
@staff_required
def list_notifications():
    notifs = list(db['notifications'].find({'target_role': 'staff'}).sort('_id', -1))
    return render_template('cart/notifications.html', notifications=notifs)

@cart_bp.route('/notifications/mark-read', methods=['POST'])
@staff_required
def mark_notifications_read():
    db['notifications'].update_many(
        {'target_role': 'staff', 'read': False},
        {'$set': {'read': True}}
    )
    flash('Todas las notificaciones fueron marcadas como leídas.', 'info')
    return redirect(url_for('cart.list_notifications'))