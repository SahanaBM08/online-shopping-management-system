from functools import wraps

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash, generate_password_hash

from db import query_db, get_db

customer_bp = Blueprint('customer', __name__)

PAYMENT_METHODS = ('Cash on Delivery', 'Simulated UPI Payment', 'Simulated Card Payment')
CANCELLABLE_STATUSES = ('Pending', 'Confirmed')


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return wrapper


def get_user_id():
    return session.get('user_id')


def _safe_next(default_url):
    """Allow redirects only to local paths (prevents open redirects)."""
    target = (request.form.get('next') or '').strip()
    if target.startswith('/') and not target.startswith('//'):
        return target
    return default_url


def _cart_totals(items):
    subtotal = round(sum(float(i['subtotal']) for i in items), 2) if items else 0.0
    delivery = 49.00 if (items and subtotal < 500) else 0.00
    return subtotal, delivery, round(subtotal + delivery, 2)


def _cart_items(uid):
    return query_db(
        "SELECT c.cart_id, c.quantity, p.product_id, p.product_name, p.selling_price, p.image_path, "
        "p.stock_quantity, (c.quantity * p.selling_price) AS subtotal "
        "FROM cart c JOIN products p ON c.product_id = p.product_id "
        "WHERE c.user_id = %s ORDER BY c.added_at DESC, c.cart_id DESC", (uid,), fetchall=True)


@customer_bp.route('/home')
def home():
    categories = query_db(
        "SELECT c.*, COUNT(p.product_id) AS product_count FROM categories c "
        "LEFT JOIN products p ON c.category_id = p.category_id AND p.is_active = 1 "
        "GROUP BY c.category_id ORDER BY c.category_name", fetchall=True)
    featured = query_db(
        "SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id "
        "WHERE p.is_active = 1 AND p.is_featured = 1 ORDER BY p.created_at DESC, p.product_id DESC LIMIT 8",
        fetchall=True)
    latest = query_db(
        "SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id "
        "WHERE p.is_active = 1 AND p.is_featured = 0 "
        "ORDER BY p.created_at DESC, p.product_id DESC LIMIT 8", fetchall=True)
    best = query_db(
        "SELECT p.*, c.category_name, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity ELSE 0 END), 0) AS sold "
        "FROM products p JOIN categories c ON p.category_id = c.category_id "
        "LEFT JOIN order_items oi ON p.product_id = oi.product_id "
        "LEFT JOIN orders o ON oi.order_id = o.order_id "
        "WHERE p.is_active = 1 GROUP BY p.product_id, c.category_name "
        "ORDER BY sold DESC, p.product_id LIMIT 8", fetchall=True)
    offers = query_db(
        "SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id "
        "WHERE p.is_active = 1 AND p.original_price > p.selling_price "
        "ORDER BY (p.original_price - p.selling_price) DESC LIMIT 4", fetchall=True)
    stats = query_db(
        "SELECT (SELECT COUNT(*) FROM products WHERE is_active = 1) AS products, "
        "(SELECT COUNT(*) FROM categories) AS categories", fetchone=True)
    return render_template('customer/home.html', categories=categories, featured=featured,
                           latest=latest, best=best, offers=offers, stats=stats)


@customer_bp.route('/products')
def products():
    search = request.args.get('q', '').strip()[:100]
    category_id = request.args.get('category', '').strip()
    if not category_id.isdigit():
        category_id = ''
    min_price = request.args.get('min_price', '').strip()
    max_price = request.args.get('max_price', '').strip()
    try:
        min_value = float(min_price) if min_price else None
        if min_value is not None and min_value < 0:
            min_value = None
    except ValueError:
        min_value = None
        min_price = ''
    try:
        max_value = float(max_price) if max_price else None
        if max_value is not None and max_value < 0:
            max_value = None
    except ValueError:
        max_value = None
        max_price = ''
    sort = request.args.get('sort', 'latest')
    if sort not in ('latest', 'price_low', 'price_high', 'popular', 'discount'):
        sort = 'latest'
    stock_filter = request.args.get('stock', '')
    if stock_filter not in ('in', 'out'):
        stock_filter = ''
    page = request.args.get('page', 1, type=int) or 1
    per_page = 12

    base = ("FROM products p JOIN categories c ON p.category_id = c.category_id "
            "WHERE p.is_active = 1")
    params = []
    if search:
        base += " AND (p.product_name LIKE %s OR p.description LIKE %s)"
        params += [f'%{search}%', f'%{search}%']
    if category_id:
        base += " AND p.category_id = %s"
        params.append(category_id)
    if min_value is not None:
        base += " AND p.selling_price >= %s"
        params.append(min_value)
    if max_value is not None:
        base += " AND p.selling_price <= %s"
        params.append(max_value)
    if stock_filter == 'in':
        base += " AND p.stock_quantity > 0"
    elif stock_filter == 'out':
        base += " AND p.stock_quantity = 0"

    total = query_db("SELECT COUNT(*) AS c " + base, params, fetchone=True)['c']
    total_pages = max(1, (total + per_page - 1) // per_page)
    if page < 1:
        page = 1
    if page > total_pages:
        page = total_pages

    order_sql = {
        'price_low': " ORDER BY p.selling_price ASC, p.product_id ASC",
        'price_high': " ORDER BY p.selling_price DESC, p.product_id DESC",
        'latest': " ORDER BY p.created_at DESC, p.product_id DESC",
        'popular': " ORDER BY (SELECT COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity ELSE 0 END), 0) "
                   "FROM order_items oi JOIN orders o ON oi.order_id = o.order_id WHERE oi.product_id = p.product_id) DESC, "
                   "p.product_id ASC",
        'discount': " ORDER BY (p.original_price - p.selling_price) DESC, p.product_id ASC",
    }[sort]
    query = ("SELECT p.*, c.category_name " + base + order_sql + " LIMIT %s OFFSET %s")
    data_params = params + [per_page, (page - 1) * per_page]
    products_list = query_db(query, data_params, fetchall=True)
    categories = query_db("SELECT * FROM categories ORDER BY category_name", fetchall=True)

    # Active filter chips for the UI
    active_filters = []
    if search:
        active_filters.append(('Search: ' + search,
                               url_for('customer.products', category=category_id, min_price=min_price,
                                       max_price=max_price, sort=sort, stock=stock_filter)))
    if category_id:
        cat_name = next((c['category_name'] for c in categories if str(c['category_id']) == category_id), '')
        active_filters.append(('Category: ' + cat_name,
                               url_for('customer.products', q=search, min_price=min_price,
                                       max_price=max_price, sort=sort, stock=stock_filter)))
    if min_price:
        active_filters.append(('Min price: ₹' + min_price,
                               url_for('customer.products', q=search, category=category_id,
                                       max_price=max_price, sort=sort, stock=stock_filter)))
    if max_price:
        active_filters.append(('Max price: ₹' + max_price,
                               url_for('customer.products', q=search, category=category_id,
                                       min_price=min_price, sort=sort, stock=stock_filter)))
    if stock_filter == 'in':
        active_filters.append(('In stock',
                               url_for('customer.products', q=search, category=category_id,
                                       min_price=min_price, max_price=max_price, sort=sort)))
    elif stock_filter == 'out':
        active_filters.append(('Out of stock',
                               url_for('customer.products', q=search, category=category_id,
                                       min_price=min_price, max_price=max_price, sort=sort)))

    return render_template('customer/products.html', products=products_list, categories=categories,
                           search=search, category_id=category_id, min_price=min_price,
                           max_price=max_price, sort=sort, stock_filter=stock_filter,
                           page=page, total_pages=total_pages, total=total,
                           active_filters=active_filters)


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
        "WHERE p.is_active = 1 AND p.category_id = %s AND p.product_id <> %s "
        "ORDER BY p.is_featured DESC, p.product_id LIMIT 4",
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
    items = _cart_items(uid)
    subtotal, delivery, grand = _cart_totals(items)
    return render_template('customer/cart.html', items=items, subtotal=subtotal,
                           delivery=delivery, grand=grand)


@customer_bp.route('/cart/add', methods=['POST'])
@login_required
def cart_add():
    uid = get_user_id()
    product_id = request.form.get('product_id', type=int)
    quantity = request.form.get('quantity', 1, type=int) or 1
    if product_id is None:
        flash('Product not found.', 'danger')
        return redirect(url_for('customer.products'))

    product = query_db(
        "SELECT * FROM products WHERE product_id = %s AND is_active = 1", (product_id,), fetchone=True)
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('customer.products'))
    if product['stock_quantity'] < 1:
        flash('This product is out of stock.', 'warning')
        return redirect(_safe_next(url_for('customer.product_detail', product_id=product_id)))

    quantity = max(1, min(quantity, product['stock_quantity']))
    existing = query_db("SELECT cart_id, quantity FROM cart WHERE user_id = %s AND product_id = %s",
                        (uid, product_id), fetchone=True)
    if existing:
        new_qty = min(existing['quantity'] + quantity, product['stock_quantity'])
        query_db("UPDATE cart SET quantity = %s WHERE cart_id = %s", (new_qty, existing['cart_id']), commit=True)
        if existing['quantity'] + quantity > product['stock_quantity']:
            flash('Quantity limited to available stock.', 'warning')
    else:
        query_db("INSERT INTO cart (user_id, product_id, quantity) VALUES (%s,%s,%s)",
                 (uid, product_id, quantity), commit=True)
    flash('Added to cart.', 'success')
    return redirect(_safe_next(url_for('customer.cart')))


@customer_bp.route('/cart/update', methods=['POST'])
@login_required
def cart_update():
    uid = get_user_id()
    cart_id = request.form.get('cart_id', type=int)
    delta = request.form.get('delta', type=int)
    quantity = request.form.get('quantity', type=int)
    item = query_db(
        "SELECT c.*, p.stock_quantity FROM cart c JOIN products p ON c.product_id = p.product_id "
        "WHERE c.cart_id = %s AND c.user_id = %s", (cart_id, uid), fetchone=True)
    if not item:
        flash('Cart item not found.', 'danger')
        return redirect(url_for('customer.cart'))

    if item['stock_quantity'] < 1:
        query_db("DELETE FROM cart WHERE cart_id = %s", (cart_id,), commit=True)
        flash('Item removed because it is out of stock.', 'warning')
        return redirect(url_for('customer.cart'))

    if delta is not None:
        new_qty = item['quantity'] + delta
    elif quantity is not None:
        new_qty = quantity
    else:
        new_qty = item['quantity']
    if new_qty < 1:
        new_qty = 1
    if new_qty > item['stock_quantity']:
        new_qty = item['stock_quantity']
        flash('Quantity adjusted to available stock.', 'warning')
    query_db("UPDATE cart SET quantity = %s WHERE cart_id = %s", (new_qty, cart_id), commit=True)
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
        "p.image_path, p.stock_quantity, p.is_active, c.category_name "
        "FROM wishlist w JOIN products p ON w.product_id = p.product_id "
        "JOIN categories c ON p.category_id = c.category_id "
        "WHERE w.user_id = %s ORDER BY w.added_at DESC", (uid,), fetchall=True)
    return render_template('customer/wishlist.html', items=items)


@customer_bp.route('/wishlist/toggle', methods=['POST'])
@login_required
def wishlist_toggle():
    uid = get_user_id()
    product_id = request.form.get('product_id', type=int)
    product = query_db("SELECT product_id FROM products WHERE product_id = %s", (product_id,), fetchone=True)
    if not product:
        flash('Product not found.', 'danger')
        return redirect(_safe_next(url_for('customer.products')))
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
    return redirect(_safe_next(url_for('customer.wishlist')))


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
        query_db("INSERT INTO cart (user_id, product_id, quantity) VALUES (%s,%s,1)",
                 (uid, product_id), commit=True)
    query_db("DELETE FROM wishlist WHERE user_id = %s AND product_id = %s", (uid, product_id), commit=True)
    flash('Moved to cart.', 'success')
    return redirect(url_for('customer.cart'))


@customer_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    uid = get_user_id()
    items = _cart_items(uid)
    if not items and request.method == 'GET':
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('customer.cart'))
    subtotal, delivery, grand = _cart_totals(items)

    addresses = query_db("SELECT * FROM addresses WHERE user_id = %s", (uid,), fetchall=True)
    default_addr = query_db("SELECT * FROM addresses WHERE user_id = %s AND is_default = 1", (uid,), fetchone=True)
    user = query_db("SELECT * FROM users WHERE user_id = %s", (uid,), fetchone=True)

    def render_checkout():
        return render_template('customer/checkout.html', items=items, subtotal=subtotal,
                               delivery=delivery, grand=grand, addresses=addresses,
                               default_addr=default_addr, user=user, form=request.form)

    if request.method == 'POST':
        address_line = request.form.get('address_line', '').strip()[:255]
        city = request.form.get('city', '').strip()[:100]
        state = request.form.get('state', '').strip()[:100]
        pin_code = request.form.get('pin_code', '').strip()
        phone = request.form.get('phone', '').strip()
        payment_method = request.form.get('payment_method', 'Cash on Delivery')
        save_address = request.form.get('save_address')

        errors = []
        if not all([address_line, city, state, pin_code, phone]):
            errors.append('Please fill all delivery details.')
        if pin_code and (not pin_code.isdigit() or len(pin_code) != 6):
            errors.append('Enter a valid 6-digit PIN code.')
        if phone and (not phone.isdigit() or len(phone) != 10):
            errors.append('Enter a valid 10-digit phone number.')
        if payment_method not in PAYMENT_METHODS:
            errors.append('Choose a valid payment method.')
        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_checkout()

        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            conn.rollback()
            conn.start_transaction()

            # Lock the cart rows and product rows so two simultaneous submissions
            # cannot both create an order. The cart is the source of truth.
            cursor.execute(
                "SELECT c.cart_id, c.quantity, p.product_id, p.product_name, p.selling_price, "
                "p.stock_quantity, p.is_active "
                "FROM cart c JOIN products p ON c.product_id = p.product_id "
                "WHERE c.user_id = %s FOR UPDATE", (uid,))
            db_items = cursor.fetchall()
            if not db_items:
                conn.rollback()
                flash('Your cart is empty or this order was already placed.', 'warning')
                return redirect(url_for('customer.cart'))

            subtotal_db = 0.0
            for it in db_items:
                if not it['is_active']:
                    raise ValueError("{} is no longer available.".format(it['product_name']))
                if it['stock_quantity'] < it['quantity']:
                    raise ValueError("Insufficient stock for {}.".format(it['product_name']))
                subtotal_db += float(it['selling_price']) * it['quantity']
            subtotal_db = round(subtotal_db, 2)
            delivery_db = 49.00 if subtotal_db < 500 else 0.00
            grand_db = round(subtotal_db + delivery_db, 2)

            full_address = "{}, {}, {} - {}".format(address_line, city, state, pin_code)
            cursor.execute(
                "INSERT INTO orders (user_id, subtotal, delivery_charge, total_amount, order_status, "
                "delivery_address, delivery_phone) VALUES (%s,%s,%s,%s,'Pending',%s,%s)",
                (uid, subtotal_db, delivery_db, grand_db, full_address, phone))
            order_id = cursor.lastrowid

            for it in db_items:
                cursor.execute(
                    "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
                    "VALUES (%s,%s,%s,%s)",
                    (order_id, it['product_id'], it['quantity'], it['selling_price']))
                cursor.execute(
                    "UPDATE products SET stock_quantity = stock_quantity - %s "
                    "WHERE product_id = %s AND stock_quantity >= %s",
                    (it['quantity'], it['product_id'], it['quantity']))
                if cursor.rowcount != 1:
                    raise ValueError("Insufficient stock for {}.".format(it['product_name']))

            cursor.execute(
                "INSERT INTO payments (order_id, payment_method, amount, payment_status) "
                "VALUES (%s,%s,%s,%s)",
                (order_id, payment_method, grand_db,
                 'Pending' if payment_method == 'Cash on Delivery' else 'Paid'))

            cursor.execute("DELETE FROM cart WHERE user_id = %s", (uid,))

            if save_address:
                cursor.execute(
                    "INSERT INTO addresses (user_id, address_line, city, state, pin_code, phone, is_default) "
                    "VALUES (%s,%s,%s,%s,%s,%s,0)",
                    (uid, address_line, city, state, pin_code, phone))

            conn.commit()
            flash('Order placed successfully!', 'success')
            return redirect(url_for('customer.order_confirmation', order_id=order_id))
        except ValueError as e:
            conn.rollback()
            flash('Order could not be placed: ' + str(e), 'danger')
            return render_checkout()
        except Exception:
            conn.rollback()
            flash('Order could not be placed. Please review your cart and try again.', 'danger')
            return render_checkout()
        finally:
            cursor.close()

    return render_checkout()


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
        "LEFT JOIN payments p ON o.order_id = p.order_id WHERE o.user_id = %s "
        "ORDER BY o.order_date DESC, o.order_id DESC", (uid,), fetchall=True)
    for o in orders_list:
        o['items'] = query_db(
            "SELECT oi.quantity, pr.product_name, pr.image_path FROM order_items oi "
            "JOIN products pr ON oi.product_id = pr.product_id WHERE oi.order_id = %s",
            (o['order_id'],), fetchall=True)
    return render_template('customer/orders.html', orders=orders_list)


@customer_bp.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    uid = get_user_id()
    order = query_db(
        "SELECT o.*, p.payment_status, p.payment_method, p.payment_date, p.amount "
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
    if order_id is None:
        flash('Order not found.', 'danger')
        return redirect(url_for('customer.orders'))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.rollback()
        conn.start_transaction()
        # Lock the order row so a repeated or concurrent cancellation
        # cannot restore stock more than once.
        cursor.execute(
            "SELECT * FROM orders WHERE order_id = %s AND user_id = %s FOR UPDATE", (order_id, uid))
        order = cursor.fetchone()
        if not order:
            conn.rollback()
            flash('Order not found.', 'danger')
            return redirect(url_for('customer.orders'))
        if order['order_status'] not in CANCELLABLE_STATUSES:
            conn.rollback()
            flash('This order cannot be cancelled.', 'warning')
            return redirect(url_for('customer.orders'))

        cursor.execute("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,))
        for it in cursor.fetchall():
            cursor.execute("UPDATE products SET stock_quantity = stock_quantity + %s WHERE product_id = %s",
                           (it['quantity'], it['product_id']))
        cursor.execute("UPDATE orders SET order_status = 'Cancelled' WHERE order_id = %s", (order_id,))
        cursor.execute("UPDATE payments SET payment_status = 'Cancelled' WHERE order_id = %s", (order_id,))
        conn.commit()
        flash('Order cancelled and stock restored.', 'success')
    except Exception:
        conn.rollback()
        flash('Cancellation failed. Please try again.', 'danger')
    finally:
        cursor.close()
    return redirect(url_for('customer.orders'))


@customer_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    uid = get_user_id()
    user = query_db("SELECT * FROM users WHERE user_id = %s", (uid,), fetchone=True)
    addresses = query_db("SELECT * FROM addresses WHERE user_id = %s ORDER BY is_default DESC, address_id DESC",
                         (uid,), fetchall=True)
    default_addr = query_db("SELECT * FROM addresses WHERE user_id = %s AND is_default = 1", (uid,), fetchone=True)

    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'update_profile':
            full_name = request.form.get('full_name', '').strip()
            phone = request.form.get('phone', '').strip()
            if not full_name:
                flash('Name is required.', 'danger')
            elif phone and (not phone.isdigit() or len(phone) != 10):
                flash('Enter a valid 10-digit phone number.', 'danger')
            else:
                query_db("UPDATE users SET full_name = %s, phone = %s WHERE user_id = %s",
                         (full_name, phone or None, uid), commit=True)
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
            if not all([address_line, city, state, pin_code]):
                flash('Please fill all address fields.', 'danger')
            elif not pin_code.isdigit() or len(pin_code) != 6:
                flash('Enter a valid 6-digit PIN code.', 'danger')
            elif phone and (not phone.isdigit() or len(phone) != 10):
                flash('Enter a valid 10-digit phone number.', 'danger')
            else:
                if request.form.get('is_default'):
                    query_db("UPDATE addresses SET is_default = 0 WHERE user_id = %s", (uid,), commit=True)
                query_db(
                    "INSERT INTO addresses (user_id, address_line, city, state, pin_code, phone, is_default) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    (uid, address_line, city, state, pin_code, phone,
                     1 if request.form.get('is_default') else 0), commit=True)
                flash('Address saved.', 'success')
        elif action == 'delete_address':
            addr_id = request.form.get('address_id', type=int)
            query_db("DELETE FROM addresses WHERE address_id = %s AND user_id = %s", (addr_id, uid), commit=True)
            flash('Address deleted.', 'info')
        return redirect(url_for('customer.profile'))

    orders_list = query_db("SELECT * FROM orders WHERE user_id = %s ORDER BY order_date DESC LIMIT 5",
                           (uid,), fetchall=True)
    return render_template('customer/profile.html', user=user, addresses=addresses,
                           default_addr=default_addr, orders=orders_list)


@customer_bp.route('/invoice/<int:order_id>')
@login_required
def invoice(order_id):
    uid = get_user_id()
    order = query_db(
        "SELECT o.*, p.payment_status, p.payment_method "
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
