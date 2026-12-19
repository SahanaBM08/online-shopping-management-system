from flask import Blueprint, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import check_password_hash, generate_password_hash
from db import query_db
from datetime import datetime

customer_bp = Blueprint('customer', __name__)


def login_required(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return wrapper


def get_user_id():
    return session.get('user_id')


@customer_bp.route('/home')
def home():
    categories = query_db("SELECT * FROM categories ORDER BY category_name", fetchall=True)
    featured = query_db(
        "SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id "
        "WHERE p.is_active = 1 AND p.is_featured = 1 ORDER BY p.created_at DESC LIMIT 8", fetchall=True)
    latest = query_db(
        "SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id "
        "WHERE p.is_active = 1 ORDER BY p.created_at DESC LIMIT 8", fetchall=True)
    best = query_db(
        "SELECT p.*, c.category_name, COALESCE(SUM(oi.quantity),0) AS sold "
        "FROM products p JOIN categories c ON p.category_id = c.category_id "
        "LEFT JOIN order_items oi ON p.product_id = oi.product_id "
        "LEFT JOIN orders o ON oi.order_id = o.order_id AND o.order_status <> 'Cancelled' "
        "WHERE p.is_active = 1 GROUP BY p.product_id ORDER BY sold DESC, p.product_id LIMIT 8", fetchall=True)
    offers = query_db(
        "SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id "
        "WHERE p.is_active = 1 AND p.original_price > p.selling_price ORDER BY (p.original_price - p.selling_price) DESC LIMIT 4",
        fetchall=True)
    return render_template('customer/home.html', categories=categories, featured=featured,
                           latest=latest, best=best, offers=offers)


@customer_bp.route('/products')
def products():
    search = request.args.get('q', '').strip()
    category_id = request.args.get('category', '')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')
    sort = request.args.get('sort', 'latest')
    stock_filter = request.args.get('stock', '')
    page = request.args.get('page', 1, type=int)
    per_page = 12

    query = ("SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id "
             "WHERE p.is_active = 1")
    params = []
    if search:
        query += " AND (p.product_name LIKE %s OR p.description LIKE %s)"
        params += [f'%{search}%', f'%{search}%']
    if category_id:
        query += " AND p.category_id = %s"
        params.append(category_id)
    if min_price:
        query += " AND p.selling_price >= %s"
        params.append(min_price)
    if max_price:
        query += " AND p.selling_price <= %s"
        params.append(max_price)
    if stock_filter == 'in':
        query += " AND p.stock_quantity > 0"
    elif stock_filter == 'out':
        query += " AND p.stock_quantity = 0"

    if sort == 'price_low':
        query += " ORDER BY p.selling_price ASC"
    elif sort == 'price_high':
        query += " ORDER BY p.selling_price DESC"
    elif sort == 'latest':
        query += " ORDER BY p.created_at DESC"
    else:
        query += " ORDER BY p.product_id DESC"

    # count
    count_query = query.replace("SELECT p.*, c.category_name", "SELECT COUNT(*) AS c")
    # remove order by for count
    if ' ORDER BY' in count_query:
        count_query = count_query.split(' ORDER BY')[0]
    total = query_db(count_query, params, fetchone=True)['c']
    total_pages = max(1, (total + per_page - 1) // per_page)
    if page < 1:
        page = 1
    if page > total_pages:
        page = total_pages
    query += " LIMIT %s OFFSET %s"
    params += [per_page, (page - 1) * per_page]

    products_list = query_db(query, params, fetchall=True)
    categories = query_db("SELECT * FROM categories ORDER BY category_name", fetchall=True)

    return render_template('customer/products.html', products=products_list, categories=categories,
                           search=search, category_id=category_id, min_price=min_price,
                           max_price=max_price, sort=sort, stock_filter=stock_filter,
                           page=page, total_pages=total_pages, total=total)


@customer_bp.route('/product/<int:product_id>')
def product_detail(product_id):
    product = query_db(
        "SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id "
        "WHERE p.product_id = %s", (product_id,), fetchone=True)
    if not product or not product['is_active']:
        flash('Product not found.', 'warning')
        return redirect(url_for('customer.products'))
    related = query_db(
        "SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id "
        "WHERE p.is_active = 1 AND p.category_id = %s AND p.product_id <> %s LIMIT 4",
        (product['category_id'], product_id), fetchall=True)
    in_wishlist = False
    if 'user_id' in session:
        w = query_db("SELECT wishlist_id FROM wishlist WHERE user_id = %s AND product_id = %s",
                     (session['user_id'], product_id), fetchone=True)
        in_wishlist = w is not None
    return render_template('customer/product_detail.html', product=product, related=related,
                           in_wishlist=in_wishlist)


@customer_bp.route('/cart')
@login_required
def cart():
    uid = get_user_id()
    items = query_db(
        "SELECT c.cart_id, c.quantity, p.product_id, p.product_name, p.selling_price, p.image_path, "
        "p.stock_quantity, (c.quantity * p.selling_price) AS subtotal "
        "FROM cart c JOIN products p ON c.product_id = p.product_id WHERE c.user_id = %s", (uid,), fetchall=True)
    subtotal = float(sum(i['subtotal'] for i in items)) if items else 0.0
    delivery = 49.00 if (items and subtotal < 500) else 0.00
    grand = subtotal + delivery
    return render_template('customer/cart.html', items=items, subtotal=subtotal, delivery=delivery, grand=grand)


@customer_bp.route('/cart/add', methods=['POST'])
@login_required
def cart_add():
    uid = get_user_id()
    product_id = request.form.get('product_id', type=int)
    quantity = request.form.get('quantity', 1, type=int)
    if quantity < 1:
        quantity = 1
    product = query_db("SELECT * FROM products WHERE product_id = %s AND is_active = 1", (product_id,), fetchone=True)
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('customer.products'))
    if quantity > product['stock_quantity']:
        flash('Requested quantity exceeds available stock.', 'warning')
        quantity = max(1, product['stock_quantity'])
    # upsert
    existing = query_db("SELECT cart_id, quantity FROM cart WHERE user_id = %s AND product_id = %s",
                        (uid, product_id), fetchone=True)
    if existing:
        new_qty = existing['quantity'] + quantity
        if new_qty > product['stock_quantity']:
            new_qty = product['stock_quantity']
        query_db("UPDATE cart SET quantity = %s WHERE cart_id = %s", (new_qty, existing['cart_id']), commit=True)
    else:
        query_db("INSERT INTO cart (user_id, product_id, quantity) VALUES (%s,%s,%s)",
                 (uid, product_id, quantity), commit=True)
    flash('Added to cart.', 'success')
    next_url = request.form.get('next') or request.referrer or url_for('customer.cart')
    return redirect(next_url)


@customer_bp.route('/cart/update', methods=['POST'])
@login_required
def cart_update():
    uid = get_user_id()
    cart_id = request.form.get('cart_id', type=int)
    quantity = request.form.get('quantity', type=int)
    item = query_db("SELECT c.*, p.stock_quantity FROM cart c JOIN products p ON c.product_id = p.product_id "
                    "WHERE c.cart_id = %s AND c.user_id = %s", (cart_id, uid), fetchone=True)
    if not item:
        flash('Cart item not found.', 'danger')
        return redirect(url_for('customer.cart'))
    if quantity < 1:
        quantity = 1
    if quantity > item['stock_quantity']:
        quantity = item['stock_quantity']
        flash('Quantity adjusted to available stock.', 'warning')
    query_db("UPDATE cart SET quantity = %s WHERE cart_id = %s", (quantity, cart_id), commit=True)
    return redirect(url_for('customer.cart'))


@customer_bp.route('/cart/remove', methods=['POST'])
@login_required
def cart_remove():
    uid = get_user_id()
    cart_id = request.form.get('cart_id', type=int)
    query_db("DELETE FROM cart WHERE cart_id = %s AND user_id = %s", (cart_id, uid), commit=True)
    flash('Item removed from cart.', 'info')
    return redirect(url_for('customer.cart'))


@customer_bp.route('/wishlist')
@login_required
def wishlist():
    uid = get_user_id()
    items = query_db(
        "SELECT w.wishlist_id, p.product_id, p.product_name, p.selling_price, p.original_price, "
        "p.image_path, p.stock_quantity, c.category_name "
        "FROM wishlist w JOIN products p ON w.product_id = p.product_id "
        "JOIN categories c ON p.category_id = c.category_id WHERE w.user_id = %s", (uid,), fetchall=True)
    return render_template('customer/wishlist.html', items=items)


@customer_bp.route('/wishlist/toggle', methods=['POST'])
@login_required
def wishlist_toggle():
    uid = get_user_id()
    product_id = request.form.get('product_id', type=int)
    existing = query_db("SELECT wishlist_id FROM wishlist WHERE user_id = %s AND product_id = %s",
                        (uid, product_id), fetchone=True)
    if existing:
        query_db("DELETE FROM wishlist WHERE wishlist_id = %s", (existing['wishlist_id'],), commit=True)
        flash('Removed from wishlist.', 'info')
    else:
        try:
            query_db("INSERT INTO wishlist (user_id, product_id) VALUES (%s,%s)", (uid, product_id), commit=True)
            flash('Added to wishlist.', 'success')
        except Exception:
            flash('Already in wishlist.', 'info')
    next_url = request.form.get('next') or request.referrer or url_for('customer.wishlist')
    return redirect(next_url)


@customer_bp.route('/wishlist/add-to-cart', methods=['POST'])
@login_required
def wishlist_to_cart():
    uid = get_user_id()
    product_id = request.form.get('product_id', type=int)
    product = query_db("SELECT * FROM products WHERE product_id = %s AND is_active = 1", (product_id,), fetchone=True)
    if not product or product['stock_quantity'] < 1:
        flash('Product is out of stock.', 'warning')
        return redirect(url_for('customer.wishlist'))
    existing = query_db("SELECT cart_id, quantity FROM cart WHERE user_id = %s AND product_id = %s",
                        (uid, product_id), fetchone=True)
    if existing:
        new_qty = min(existing['quantity'] + 1, product['stock_quantity'])
        query_db("UPDATE cart SET quantity = %s WHERE cart_id = %s", (new_qty, existing['cart_id']), commit=True)
    else:
        query_db("INSERT INTO cart (user_id, product_id, quantity) VALUES (%s,%s,1)", (uid, product_id), commit=True)
    query_db("DELETE FROM wishlist WHERE user_id = %s AND product_id = %s", (uid, product_id), commit=True)
    flash('Moved to cart.', 'success')
    return redirect(url_for('customer.cart'))


@customer_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    uid = get_user_id()
    items = query_db(
        "SELECT c.cart_id, c.quantity, p.product_id, p.product_name, p.selling_price, p.image_path, "
        "p.stock_quantity, (c.quantity * p.selling_price) AS subtotal "
        "FROM cart c JOIN products p ON c.product_id = p.product_id WHERE c.user_id = %s", (uid,), fetchall=True)
    if not items:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('customer.cart'))
    subtotal = float(sum(i['subtotal'] for i in items))
    delivery = 49.00 if subtotal < 500 else 0.00
    grand = subtotal + delivery

    addresses = query_db("SELECT * FROM addresses WHERE user_id = %s", (uid,), fetchall=True)
    default_addr = query_db("SELECT * FROM addresses WHERE user_id = %s AND is_default = 1", (uid,), fetchone=True)
    user = query_db("SELECT * FROM users WHERE user_id = %s", (uid,), fetchone=True)

    if request.method == 'POST':
        address_line = request.form.get('address_line', '').strip()
        city = request.form.get('city', '').strip()
        state = request.form.get('state', '').strip()
        pin_code = request.form.get('pin_code', '').strip()
        phone = request.form.get('phone', '').strip()
        payment_method = request.form.get('payment_method', 'Cash on Delivery')
        save_address = request.form.get('save_address')

        if not all([address_line, city, state, pin_code, phone]):
            flash('Please fill all delivery details.', 'danger')
            return render_template('customer/checkout.html', items=items, subtotal=subtotal,
                                   delivery=delivery, grand=grand, addresses=addresses,
                                   default_addr=default_addr, user=user)
        if not pin_code.isdigit() or len(pin_code) != 6:
            flash('Enter a valid 6-digit PIN code.', 'danger')
            return render_template('customer/checkout.html', items=items, subtotal=subtotal,
                                   delivery=delivery, grand=grand, addresses=addresses,
                                   default_addr=default_addr, user=user)

        # Validate stock and recompute total from DB prices
        from db import get_db
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            conn.rollback()
            conn.start_transaction()
            # re-check stock
            for it in items:
                cursor.execute("SELECT stock_quantity, selling_price FROM products WHERE product_id = %s FOR UPDATE",
                               (it['product_id'],))
                row = cursor.fetchone()
                if not row or row['stock_quantity'] < it['quantity']:
                    raise Exception(f"Insufficient stock for {it['product_name']}")
            # recompute subtotal
            subtotal_db = 0
            for it in items:
                cursor.execute("SELECT selling_price FROM products WHERE product_id = %s", (it['product_id'],))
                price = cursor.fetchone()['selling_price']
                subtotal_db += float(price) * it['quantity']
            delivery_db = 49.00 if subtotal_db < 500 else 0.00
            grand_db = subtotal_db + delivery_db

            full_address = f"{address_line}, {city}, {state} - {pin_code}"

            # create order
            cursor.execute(
                "INSERT INTO orders (user_id, subtotal, delivery_charge, total_amount, order_status, "
                "delivery_address, delivery_phone) VALUES (%s,%s,%s,%s,'Pending',%s,%s)",
                (uid, subtotal_db, delivery_db, grand_db, full_address, phone))
            order_id = cursor.lastrowid

            # order items + reduce stock
            for it in items:
                cursor.execute("SELECT selling_price FROM products WHERE product_id = %s", (it['product_id'],))
                price = cursor.fetchone()['selling_price']
                cursor.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (%s,%s,%s,%s)",
                    (order_id, it['product_id'], it['quantity'], price))
                cursor.execute(
                    "UPDATE products SET stock_quantity = stock_quantity - %s WHERE product_id = %s",
                    (it['quantity'], it['product_id']))

            # payment record
            cursor.execute(
                "INSERT INTO payments (order_id, payment_method, amount, payment_status) VALUES (%s,%s,%s,%s)",
                (order_id, payment_method, grand_db,
                 'Pending' if payment_method == 'Cash on Delivery' else 'Paid'))

            # clear cart
            cursor.execute("DELETE FROM cart WHERE user_id = %s", (uid,))

            # save address if requested
            if save_address:
                cursor.execute(
                    "INSERT INTO addresses (user_id, address_line, city, state, pin_code, phone, is_default) "
                    "VALUES (%s,%s,%s,%s,%s,%s,0)", (uid, address_line, city, state, pin_code, phone))

            conn.commit()

            flash('Order placed successfully!', 'success')
            return redirect(url_for('customer.order_confirmation', order_id=order_id))
        except Exception as e:
            conn.rollback()
            flash(f'Order could not be placed: {e}', 'danger')
            return render_template('customer/checkout.html', items=items, subtotal=subtotal,
                                   delivery=delivery, grand=grand, addresses=addresses,
                                   default_addr=default_addr, user=user)
        finally:
            cursor.close()

    return render_template('customer/checkout.html', items=items, subtotal=subtotal,
                           delivery=delivery, grand=grand, addresses=addresses,
                           default_addr=default_addr, user=user)


@customer_bp.route('/order/confirmation/<int:order_id>')
@login_required
def order_confirmation(order_id):
    uid = get_user_id()
    order = query_db("SELECT * FROM orders WHERE order_id = %s AND user_id = %s", (order_id, uid), fetchone=True)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('customer.orders'))
    items = query_db(
        "SELECT oi.*, p.product_name, p.image_path FROM order_items oi "
        "JOIN products p ON oi.product_id = p.product_id WHERE oi.order_id = %s", (order_id,), fetchall=True)
    payment = query_db("SELECT * FROM payments WHERE order_id = %s", (order_id,), fetchone=True)
    return render_template('customer/order_confirmation.html', order=order, items=items, payment=payment)


@customer_bp.route('/orders')
@login_required
def orders():
    uid = get_user_id()
    orders_list = query_db(
        "SELECT o.*, p.payment_status, p.payment_method FROM orders o "
        "LEFT JOIN payments p ON o.order_id = p.order_id WHERE o.user_id = %s ORDER BY o.order_date DESC",
        (uid,), fetchall=True)
    # attach item summary
    for o in orders_list:
        o['items'] = query_db(
            "SELECT oi.quantity, pr.product_name FROM order_items oi JOIN products pr ON oi.product_id = pr.product_id "
            "WHERE oi.order_id = %s", (o['order_id'],), fetchall=True)
    return render_template('customer/orders.html', orders=orders_list)


@customer_bp.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    uid = get_user_id()
    order = query_db("SELECT o.*, p.payment_status, p.payment_method, p.payment_date, p.amount "
                     "FROM orders o LEFT JOIN payments p ON o.order_id = p.order_id "
                     "WHERE o.order_id = %s AND o.user_id = %s", (order_id, uid), fetchone=True)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('customer.orders'))
    items = query_db(
        "SELECT oi.*, p.product_name, p.image_path FROM order_items oi "
        "JOIN products p ON oi.product_id = p.product_id WHERE oi.order_id = %s", (order_id,), fetchall=True)
    return render_template('customer/order_detail.html', order=order, items=items)


@customer_bp.route('/order/cancel', methods=['POST'])
@login_required
def cancel_order():
    uid = get_user_id()
    order_id = request.form.get('order_id', type=int)
    order = query_db("SELECT * FROM orders WHERE order_id = %s AND user_id = %s", (order_id, uid), fetchone=True)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('customer.orders'))
    if order['order_status'] not in ('Pending', 'Confirmed'):
        flash('This order cannot be cancelled.', 'warning')
        return redirect(url_for('customer.orders'))

    from db import get_db
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.rollback()
        conn.start_transaction()
        cursor.execute("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,))
        items = cursor.fetchall()
        for it in items:
            cursor.execute("UPDATE products SET stock_quantity = stock_quantity + %s WHERE product_id = %s",
                           (it['quantity'], it['product_id']))
        cursor.execute("UPDATE orders SET order_status = 'Cancelled' WHERE order_id = %s", (order_id,))
        cursor.execute("UPDATE payments SET payment_status = 'Cancelled' WHERE order_id = %s", (order_id,))
        conn.commit()
        flash('Order cancelled and stock restored.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Cancellation failed: {e}', 'danger')
    finally:
        cursor.close()
    return redirect(url_for('customer.orders'))


@customer_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    uid = get_user_id()
    user = query_db("SELECT * FROM users WHERE user_id = %s", (uid,), fetchone=True)
    addresses = query_db("SELECT * FROM addresses WHERE user_id = %s", (uid,), fetchall=True)
    default_addr = query_db("SELECT * FROM addresses WHERE user_id = %s AND is_default = 1", (uid,), fetchone=True)

    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_profile':
            full_name = request.form.get('full_name', '').strip()
            phone = request.form.get('phone', '').strip()
            if not full_name:
                flash('Name is required.', 'danger')
            else:
                query_db("UPDATE users SET full_name = %s, phone = %s WHERE user_id = %s",
                         (full_name, phone, uid), commit=True)
                session['user_name'] = full_name
                flash('Profile updated.', 'success')
        elif action == 'change_password':
            current = request.form.get('current_password', '')
            new_pw = request.form.get('new_password', '')
            confirm = request.form.get('confirm_new_password', '')
            if not check_password_hash(user['password_hash'], current):
                flash('Current password is incorrect.', 'danger')
            elif len(new_pw) < 6:
                flash('New password must be at least 6 characters.', 'danger')
            elif new_pw != confirm:
                flash('New passwords do not match.', 'danger')
            else:
                query_db("UPDATE users SET password_hash = %s WHERE user_id = %s",
                         (generate_password_hash(new_pw), uid), commit=True)
                flash('Password changed successfully.', 'success')
        elif action == 'save_address':
            address_line = request.form.get('address_line', '').strip()
            city = request.form.get('city', '').strip()
            state = request.form.get('state', '').strip()
            pin_code = request.form.get('pin_code', '').strip()
            phone = request.form.get('phone', '').strip()
            if all([address_line, city, state, pin_code]):
                # unset previous default if requested
                if request.form.get('is_default'):
                    query_db("UPDATE addresses SET is_default = 0 WHERE user_id = %s", (uid,), commit=True)
                query_db(
                    "INSERT INTO addresses (user_id, address_line, city, state, pin_code, phone, is_default) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (uid, address_line, city, state, pin_code, phone, 1 if request.form.get('is_default') else 0),
                    commit=True)
                flash('Address saved.', 'success')
            else:
                flash('Please fill all address fields.', 'danger')
        elif action == 'delete_address':
            addr_id = request.form.get('address_id', type=int)
            query_db("DELETE FROM addresses WHERE address_id = %s AND user_id = %s", (addr_id, uid), commit=True)
            flash('Address deleted.', 'info')
        return redirect(url_for('customer.profile'))

    orders_list = query_db("SELECT * FROM orders WHERE user_id = %s ORDER BY order_date DESC LIMIT 5", (uid,), fetchall=True)
    return render_template('customer/profile.html', user=user, addresses=addresses,
                           default_addr=default_addr, orders=orders_list)


@customer_bp.route('/invoice/<int:order_id>')
@login_required
def invoice(order_id):
    uid = get_user_id()
    order = query_db("SELECT o.*, p.payment_status, p.payment_method "
                     "FROM orders o LEFT JOIN payments p ON o.order_id = p.order_id "
                     "WHERE o.order_id = %s AND o.user_id = %s", (order_id, uid), fetchone=True)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('customer.orders'))
    items = query_db(
        "SELECT oi.*, pr.product_name FROM order_items oi JOIN products pr ON oi.product_id = pr.product_id "
        "WHERE oi.order_id = %s", (order_id,), fetchall=True)
    user = query_db("SELECT * FROM users WHERE user_id = %s", (uid,), fetchone=True)
    return render_template('customer/invoice.html', order=order, items=items, user=user)