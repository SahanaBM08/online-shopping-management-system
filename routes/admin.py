import csv
import io
import os
import re
import uuid
from functools import wraps

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, send_file
from werkzeug.utils import secure_filename
from PIL import Image

from db import query_db, get_db
from config import Config

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

ORDER_STATUSES = ['Pending', 'Confirmed', 'Shipped', 'Delivered', 'Cancelled']
STATUS_TRANSITIONS = {
    'Pending': ['Confirmed', 'Cancelled'],
    'Confirmed': ['Shipped', 'Cancelled'],
    'Shipped': ['Delivered'],
    'Delivered': [],
    'Cancelled': [],
}
PLACEHOLDER_IMAGE = '/static/images/placeholder.jpg'
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session or session.get('user_role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('auth.admin_login'))
        return f(*args, **kwargs)
    return wrapper


def _clean_date(value):
    value = (value or '').strip()
    return value if DATE_RE.match(value) else ''


def _save_uploaded_image(file):
    """Validate and save a product image with a safe random filename.

    Returns (image_path, error_message).
    """
    if not file or not file.filename:
        return None, None
    filename = secure_filename(file.filename)
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    if ext not in Config.ALLOWED_EXTENSIONS:
        return None, 'Invalid image type. Use JPG, PNG, GIF or WEBP.'
    if ext == 'jpeg':
        ext = 'jpg'
    try:
        file.stream.seek(0)
        img = Image.open(file.stream)
        img.verify()
    except Exception:
        return None, 'The uploaded file is not a valid image.'
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    save_name = "prod_{}.{}".format(uuid.uuid4().hex, ext)
    file.stream.seek(0)
    file.save(os.path.join(Config.UPLOAD_FOLDER, save_name))
    return '/static/uploads/' + save_name, None


@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    kpis = {}
    # Explicit, single-source SQL definitions for each dashboard metric.
    kpis['order_value'] = query_db(
        "SELECT COALESCE(SUM(total_amount),0) AS v FROM orders "
        "WHERE order_status <> 'Cancelled'", fetchone=True)['v']
    kpis['orders'] = query_db("SELECT COUNT(*) AS v FROM orders", fetchone=True)['v']
    kpis['customers'] = query_db(
        "SELECT COUNT(*) AS v FROM users WHERE role = 'customer'", fetchone=True)['v']
    kpis['products'] = query_db(
        "SELECT COUNT(*) AS v FROM products WHERE is_active = 1", fetchone=True)['v']
    kpis['pending'] = query_db(
        "SELECT COUNT(*) AS v FROM orders WHERE order_status = 'Pending'", fetchone=True)['v']
    kpis['lowstock'] = query_db(
        "SELECT COUNT(*) AS v FROM products WHERE stock_quantity <= 5 AND is_active = 1",
        fetchone=True)['v']
    kpis['collected'] = query_db(
        "SELECT COALESCE(SUM(amount),0) AS v FROM payments WHERE payment_status = 'Paid'",
        fetchone=True)['v']
    kpis['pending_payments'] = query_db(
        "SELECT COALESCE(SUM(amount),0) AS v FROM payments WHERE payment_status = 'Pending'",
        fetchone=True)['v']
    kpis['cancelled_value'] = query_db(
        "SELECT COALESCE(SUM(total_amount),0) AS v FROM orders WHERE order_status = 'Cancelled'",
        fetchone=True)['v']
    kpis['cancelled_orders'] = query_db(
        "SELECT COUNT(*) AS v FROM orders WHERE order_status = 'Cancelled'", fetchone=True)['v']

    year = query_db("SELECT YEAR(CURDATE()) AS y", fetchone=True)['y']
    monthly_rows = query_db(
        "SELECT MONTH(order_date) AS month_number, "
        "DATE_FORMAT(order_date, '%M') AS month_name, "
        "COUNT(order_id) AS total_orders, "
        "COALESCE(SUM(total_amount), 0) AS total_revenue "
        "FROM orders WHERE YEAR(order_date) = %s AND order_status <> 'Cancelled' "
        "GROUP BY MONTH(order_date), DATE_FORMAT(order_date, '%M') "
        "ORDER BY MONTH(order_date)",
        (year,), fetchall=True) or []
    month_names = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
                   'August', 'September', 'October', 'November', 'December']
    by_month = {int(r['month_number']): r for r in monthly_rows}
    monthly = []
    for i, name in enumerate(month_names, start=1):
        row = by_month.get(i)
        monthly.append({
            'month_number': i,
            'month_name': name,
            'total_orders': int(row['total_orders']) if row else 0,
            'total_revenue': float(row['total_revenue']) if row else 0.0,
        })

    status_rows = query_db(
        "SELECT order_status, COUNT(*) AS c FROM orders GROUP BY order_status", fetchall=True)
    status_counts = {s: 0 for s in ORDER_STATUSES}
    for r in status_rows:
        status_counts[r['order_status']] = int(r['c'])

    top_products = query_db(
        "SELECT p.product_name, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity ELSE 0 END),0) AS sold, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity*oi.unit_price ELSE 0 END),0) AS revenue "
        "FROM products p LEFT JOIN order_items oi ON p.product_id = oi.product_id "
        "LEFT JOIN orders o ON oi.order_id = o.order_id "
        "GROUP BY p.product_id, p.product_name ORDER BY sold DESC, revenue DESC LIMIT 5", fetchall=True)

    recent = query_db(
        "SELECT o.order_id, o.order_date, o.total_amount, o.order_status, u.full_name, "
        "pay.payment_status, pay.payment_method "
        "FROM orders o JOIN users u ON o.user_id = u.user_id "
        "LEFT JOIN payments pay ON o.order_id = pay.order_id "
        "ORDER BY o.order_date DESC, o.order_id DESC LIMIT 8", fetchall=True)

    low_list = query_db(
        "SELECT product_id, product_name, stock_quantity FROM products "
        "WHERE stock_quantity <= 5 AND is_active = 1 ORDER BY stock_quantity ASC, product_id LIMIT 8",
        fetchall=True)

    return render_template('admin/dashboard.html', kpis=kpis, monthly=monthly, year=year,
                           status_labels=ORDER_STATUSES,
                           status_values=[status_counts[s] for s in ORDER_STATUSES],
                           top_products=top_products or [], recent=recent or [],
                           low_list=low_list or [])


# ---------- Products ----------
@admin_bp.route('/products')
@admin_required
def products():
    search = request.args.get('q', '').strip()
    category_id = request.args.get('category', '').strip()
    if not category_id.isdigit():
        category_id = ''
    status = request.args.get('status', '')
    query = ("SELECT p.*, c.category_name FROM products p "
             "JOIN categories c ON p.category_id = c.category_id WHERE 1=1")
    params = []
    if search:
        query += " AND p.product_name LIKE %s"
        params.append(f'%{search}%')
    if category_id:
        query += " AND p.category_id = %s"
        params.append(category_id)
    if status == 'active':
        query += " AND p.is_active = 1"
    elif status == 'inactive':
        query += " AND p.is_active = 0"
    query += " ORDER BY p.product_id DESC"
    products_list = query_db(query, params, fetchall=True)
    categories = query_db("SELECT * FROM categories ORDER BY category_name", fetchall=True)
    low_stock = query_db("SELECT COUNT(*) AS c FROM products WHERE is_active = 1 AND stock_quantity <= 5",
                         fetchone=True)['c']
    return render_template('admin/products.html', products=products_list, categories=categories,
                           search=search, category_id=category_id, status=status, low_stock=low_stock)


def _product_form_values():
    return {
        'product_name': request.form.get('product_name', '').strip(),
        'category_id': request.form.get('category_id', type=int),
        'description': request.form.get('description', '').strip(),
        'original_price': request.form.get('original_price', type=float),
        'selling_price': request.form.get('selling_price', type=float),
        'stock_quantity': request.form.get('stock_quantity', type=int),
        'is_featured': 1 if request.form.get('is_featured') else 0,
        'is_active': 1 if request.form.get('is_active') else 0,
    }


def _validate_product(values):
    errors = []
    if not values['product_name']:
        errors.append('Product name is required.')
    elif len(values['product_name']) > 150:
        errors.append('Product name must be 150 characters or fewer.')
    if not values['category_id']:
        errors.append('Category is required.')
    else:
        cat = query_db("SELECT category_id FROM categories WHERE category_id = %s",
                       (values['category_id'],), fetchone=True)
        if not cat:
            errors.append('Select a valid category.')
    if values['original_price'] is None or values['original_price'] < 0:
        errors.append('Original price must be non-negative.')
    if values['selling_price'] is None or values['selling_price'] < 0:
        errors.append('Selling price must be non-negative.')
    if values['stock_quantity'] is None or values['stock_quantity'] < 0:
        errors.append('Stock must be a non-negative number.')
    if len(values['description']) > 2000:
        errors.append('Description is too long.')
    return errors


@admin_bp.route('/products/add', methods=['GET', 'POST'])
@admin_required
def product_add():
    categories = query_db("SELECT * FROM categories ORDER BY category_name", fetchall=True)
    if request.method == 'POST':
        values = _product_form_values()
        errors = _validate_product(values)
        image_path = PLACEHOLDER_IMAGE
        file = request.files.get('image')
        if file and file.filename:
            saved, err = _save_uploaded_image(file)
            if err:
                errors.append(err)
            elif saved:
                image_path = saved
        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin/product_form.html', categories=categories,
                                   product=values, mode='add')
        query_db(
            "INSERT INTO products (category_id, product_name, description, original_price, selling_price, "
            "stock_quantity, image_path, is_featured, is_active) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (values['category_id'], values['product_name'], values['description'],
             values['original_price'], values['selling_price'], values['stock_quantity'],
             image_path, values['is_featured'], values['is_active']), commit=True)
        flash('Product added.', 'success')
        return redirect(url_for('admin.products'))
    return render_template('admin/product_form.html', categories=categories, product={}, mode='add')


@admin_bp.route('/products/edit/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def product_edit(product_id):
    product = query_db("SELECT * FROM products WHERE product_id = %s", (product_id,), fetchone=True)
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('admin.products'))
    categories = query_db("SELECT * FROM categories ORDER BY category_name", fetchall=True)
    if request.method == 'POST':
        values = _product_form_values()
        errors = _validate_product(values)
        image_path = product['image_path'] or PLACEHOLDER_IMAGE
        file = request.files.get('image')
        if file and file.filename:
            saved, err = _save_uploaded_image(file)
            if err:
                errors.append(err)
            elif saved:
                image_path = saved
        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin/product_form.html', categories=categories,
                                   product=values, mode='edit', product_id=product_id)
        query_db(
            "UPDATE products SET category_id=%s, product_name=%s, description=%s, original_price=%s, "
            "selling_price=%s, stock_quantity=%s, image_path=%s, is_featured=%s, is_active=%s "
            "WHERE product_id=%s",
            (values['category_id'], values['product_name'], values['description'],
             values['original_price'], values['selling_price'], values['stock_quantity'],
             image_path, values['is_featured'], values['is_active'], product_id), commit=True)
        flash('Product updated.', 'success')
        return redirect(url_for('admin.products'))
    return render_template('admin/product_form.html', categories=categories, product=product,
                           mode='edit', product_id=product_id)


@admin_bp.route('/products/deactivate/<int:product_id>', methods=['POST'])
@admin_required
def product_deactivate(product_id):
    query_db("UPDATE products SET is_active = 0 WHERE product_id = %s", (product_id,), commit=True)
    flash('Product deactivated.', 'info')
    return redirect(url_for('admin.products'))


@admin_bp.route('/products/activate/<int:product_id>', methods=['POST'])
@admin_required
def product_activate(product_id):
    query_db("UPDATE products SET is_active = 1 WHERE product_id = %s", (product_id,), commit=True)
    flash('Product activated.', 'success')
    return redirect(url_for('admin.products'))


# ---------- Categories ----------
@admin_bp.route('/categories')
@admin_required
def categories():
    cats = query_db(
        "SELECT c.*, COUNT(p.product_id) AS product_count "
        "FROM categories c LEFT JOIN products p ON c.category_id = p.category_id "
        "GROUP BY c.category_id ORDER BY c.category_name", fetchall=True)
    return render_template('admin/categories.html', categories=cats)


@admin_bp.route('/categories/add', methods=['POST'])
@admin_required
def category_add():
    name = request.form.get('category_name', '').strip()
    desc = request.form.get('description', '').strip()
    if not name:
        flash('Category name is required.', 'danger')
        return redirect(url_for('admin.categories'))
    try:
        query_db("INSERT INTO categories (category_name, description) VALUES (%s,%s)", (name, desc), commit=True)
        flash('Category added.', 'success')
    except Exception:
        flash('Could not add category. The name may already exist.', 'danger')
    return redirect(url_for('admin.categories'))


@admin_bp.route('/categories/edit', methods=['POST'])
@admin_required
def category_edit():
    cid = request.form.get('category_id', type=int)
    name = request.form.get('category_name', '').strip()
    desc = request.form.get('description', '').strip()
    if not name:
        flash('Category name is required.', 'danger')
        return redirect(url_for('admin.categories'))
    try:
        query_db("UPDATE categories SET category_name=%s, description=%s WHERE category_id=%s",
                 (name, desc, cid), commit=True)
        flash('Category updated.', 'success')
    except Exception:
        flash('Could not update category. The name may already exist.', 'danger')
    return redirect(url_for('admin.categories'))


@admin_bp.route('/categories/delete/<int:category_id>', methods=['POST'])
@admin_required
def category_delete(category_id):
    cnt = query_db("SELECT COUNT(*) AS c FROM products WHERE category_id = %s",
                   (category_id,), fetchone=True)['c']
    if cnt > 0:
        flash('Cannot delete a category that contains products.', 'danger')
        return redirect(url_for('admin.categories'))
    query_db("DELETE FROM categories WHERE category_id = %s", (category_id,), commit=True)
    flash('Category deleted.', 'success')
    return redirect(url_for('admin.categories'))


# ---------- Inventory ----------
@admin_bp.route('/inventory')
@admin_required
def inventory():
    search = request.args.get('q', '').strip()
    query = ("SELECT p.product_id, p.product_name, p.stock_quantity, c.category_name "
             "FROM products p JOIN categories c ON p.category_id = c.category_id WHERE p.is_active = 1")
    params = []
    if search:
        query += " AND p.product_name LIKE %s"
        params.append(f'%{search}%')
    query += " ORDER BY p.stock_quantity ASC, p.product_id ASC"
    products_list = query_db(query, params, fetchall=True)
    low_count = query_db(
        "SELECT COUNT(*) AS c FROM products WHERE is_active = 1 AND stock_quantity <= 5",
        fetchone=True)['c']
    out_count = query_db(
        "SELECT COUNT(*) AS c FROM products WHERE is_active = 1 AND stock_quantity = 0",
        fetchone=True)['c']
    return render_template('admin/inventory.html', products=products_list, search=search,
                           low_count=low_count, out_count=out_count)


@admin_bp.route('/inventory/update', methods=['POST'])
@admin_required
def inventory_update():
    pid = request.form.get('product_id', type=int)
    stock = request.form.get('stock_quantity', type=int)
    if stock is None or stock < 0:
        flash('Stock must be a non-negative number.', 'danger')
        return redirect(url_for('admin.inventory'))
    product = query_db("SELECT product_id FROM products WHERE product_id = %s", (pid,), fetchone=True)
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('admin.inventory'))
    query_db("UPDATE products SET stock_quantity = %s WHERE product_id = %s", (stock, pid), commit=True)
    flash('Stock updated.', 'success')
    return redirect(url_for('admin.inventory'))


# ---------- Orders ----------
@admin_bp.route('/orders')
@admin_required
def orders():
    search = request.args.get('q', '').strip()
    status = request.args.get('status', '')
    date_from = _clean_date(request.args.get('date_from'))
    date_to = _clean_date(request.args.get('date_to'))
    query = ("SELECT o.*, u.full_name, u.email, pay.payment_method, pay.payment_status "
             "FROM orders o JOIN users u ON o.user_id = u.user_id "
             "LEFT JOIN payments pay ON o.order_id = pay.order_id WHERE 1=1")
    params = []
    if search:
        query += " AND (o.order_id = %s OR u.full_name LIKE %s)"
        try:
            params.append(int(search))
        except ValueError:
            params.append(0)
        params.append(f'%{search}%')
    if status in ORDER_STATUSES:
        query += " AND o.order_status = %s"
        params.append(status)
    if date_from:
        query += " AND DATE(o.order_date) >= %s"
        params.append(date_from)
    if date_to:
        query += " AND DATE(o.order_date) <= %s"
        params.append(date_to)
    query += " ORDER BY o.order_date DESC, o.order_id DESC"
    orders_list = query_db(query, params, fetchall=True)
    for o in orders_list:
        o['items'] = query_db(
            "SELECT oi.quantity, pr.product_name FROM order_items oi "
            "JOIN products pr ON oi.product_id = pr.product_id WHERE oi.order_id = %s",
            (o['order_id'],), fetchall=True)
    return render_template('admin/orders.html', orders=orders_list, search=search, status=status,
                           date_from=date_from, date_to=date_to)


@admin_bp.route('/order/<int:order_id>')
@admin_required
def order_detail(order_id):
    order = query_db(
        "SELECT o.*, u.full_name, u.email, u.phone FROM orders o "
        "JOIN users u ON o.user_id = u.user_id WHERE o.order_id = %s", (order_id,), fetchone=True)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('admin.orders'))
    items = query_db(
        "SELECT oi.*, p.product_name, p.image_path FROM order_items oi "
        "JOIN products p ON oi.product_id = p.product_id WHERE oi.order_id = %s", (order_id,), fetchall=True)
    payment = query_db("SELECT * FROM payments WHERE order_id = %s", (order_id,), fetchone=True)
    allowed_next = STATUS_TRANSITIONS.get(order['order_status'], [])
    return render_template('admin/order_detail.html', order=order, items=items, payment=payment,
                           allowed_next=allowed_next, all_statuses=ORDER_STATUSES)


@admin_bp.route('/order/update-status', methods=['POST'])
@admin_required
def order_update_status():
    order_id = request.form.get('order_id', type=int)
    new_status = request.form.get('status')
    if new_status not in ORDER_STATUSES:
        flash('Invalid status.', 'danger')
        return redirect(url_for('admin.orders'))
    if order_id is None:
        flash('Order not found.', 'danger')
        return redirect(url_for('admin.orders'))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.rollback()
        conn.start_transaction()
        # Lock order row: status change, stock restore and payment update
        # all happen in one atomic transaction.
        cursor.execute("SELECT order_status FROM orders WHERE order_id = %s FOR UPDATE", (order_id,))
        order = cursor.fetchone()
        if not order:
            conn.rollback()
            flash('Order not found.', 'danger')
            return redirect(url_for('admin.orders'))
        current = order['order_status']
        if new_status not in STATUS_TRANSITIONS.get(current, []):
            conn.rollback()
            flash('Cannot move order from {} to {}.'.format(current, new_status), 'danger')
            return redirect(url_for('admin.order_detail', order_id=order_id))

        cursor.execute("UPDATE orders SET order_status = %s WHERE order_id = %s", (new_status, order_id))
        if new_status == 'Cancelled':
            cursor.execute("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,))
            for it in cursor.fetchall():
                cursor.execute("UPDATE products SET stock_quantity = stock_quantity + %s WHERE product_id = %s",
                               (it['quantity'], it['product_id']))
            cursor.execute("UPDATE payments SET payment_status = 'Cancelled' WHERE order_id = %s", (order_id,))
        elif new_status == 'Delivered':
            cursor.execute(
                "UPDATE payments SET payment_status = 'Paid' WHERE order_id = %s AND payment_status = 'Pending'",
                (order_id,))
        conn.commit()
        flash('Order status updated.', 'success')
    except Exception:
        conn.rollback()
        flash('Order status could not be updated.', 'danger')
    finally:
        cursor.close()
    return redirect(url_for('admin.order_detail', order_id=order_id))


# ---------- Customers ----------
@admin_bp.route('/customers')
@admin_required
def customers():
    customers_list = query_db(
        "SELECT u.user_id, u.full_name, u.email, u.phone, u.created_at, "
        "COUNT(o.order_id) AS order_count, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN o.total_amount ELSE 0 END),0) AS total_spent "
        "FROM users u LEFT JOIN orders o ON u.user_id = o.user_id "
        "WHERE u.role = 'customer' GROUP BY u.user_id, u.full_name, u.email, u.phone, u.created_at "
        "ORDER BY u.created_at DESC, u.user_id", fetchall=True)
    return render_template('admin/customers.html', customers=customers_list)


@admin_bp.route('/customer/<int:user_id>')
@admin_required
def customer_detail(user_id):
    customer = query_db("SELECT user_id, full_name, email, phone, role, created_at FROM users "
                        "WHERE user_id = %s AND role = 'customer'", (user_id,), fetchone=True)
    if not customer:
        flash('Customer not found.', 'danger')
        return redirect(url_for('admin.customers'))
    orders_list = query_db(
        "SELECT o.*, pay.payment_status FROM orders o LEFT JOIN payments pay ON o.order_id = pay.order_id "
        "WHERE o.user_id = %s ORDER BY o.order_date DESC, o.order_id DESC", (user_id,), fetchall=True)
    return render_template('admin/customer_detail.html', customer=customer, orders=orders_list)


# ---------- Payments ----------
@admin_bp.route('/payments')
@admin_required
def payments():
    status = request.args.get('status', '')
    query = ("SELECT pay.*, o.order_date, u.full_name "
             "FROM payments pay JOIN orders o ON pay.order_id = o.order_id "
             "JOIN users u ON o.user_id = u.user_id WHERE 1=1")
    params = []
    if status in ('Pending', 'Paid', 'Cancelled'):
        query += " AND pay.payment_status = %s"
        params.append(status)
    query += " ORDER BY pay.payment_date DESC, pay.payment_id DESC"
    payments_list = query_db(query, params, fetchall=True)
    summary = query_db(
        "SELECT COALESCE(SUM(CASE WHEN payment_status='Paid' THEN amount ELSE 0 END),0) AS paid, "
        "COALESCE(SUM(CASE WHEN payment_status='Pending' THEN amount ELSE 0 END),0) AS pending, "
        "COALESCE(SUM(CASE WHEN payment_status='Cancelled' THEN amount ELSE 0 END),0) AS cancelled "
        "FROM payments", fetchone=True)
    return render_template('admin/payments.html', payments=payments_list, status=status, summary=summary)


# ---------- Reports ----------
def _report_filters(date_from, date_to):
    sql = ''
    params = []
    if date_from:
        sql += " AND DATE(o.order_date) >= %s"
        params.append(date_from)
    if date_to:
        sql += " AND DATE(o.order_date) <= %s"
        params.append(date_to)
    return sql, params


@admin_bp.route('/reports')
@admin_required
def reports():
    date_from = _clean_date(request.args.get('date_from'))
    date_to = _clean_date(request.args.get('date_to'))
    date_sql, date_params = _report_filters(date_from, date_to)

    daily = query_db(
        "SELECT DATE(o.order_date) AS d, COUNT(*) AS orders, COALESCE(SUM(o.total_amount),0) AS revenue "
        "FROM orders o WHERE o.order_status <> 'Cancelled'" + date_sql +
        " GROUP BY DATE(o.order_date) ORDER BY d DESC", date_params, fetchall=True)

    year = query_db("SELECT YEAR(CURDATE()) AS y", fetchone=True)['y']
    monthly_rows = query_db(
        "SELECT MONTH(order_date) AS month_number, "
        "DATE_FORMAT(order_date, '%M') AS month_name, "
        "COUNT(order_id) AS total_orders, "
        "COALESCE(SUM(total_amount), 0) AS total_revenue "
        "FROM orders WHERE YEAR(order_date) = %s AND order_status <> 'Cancelled' "
        "GROUP BY MONTH(order_date), DATE_FORMAT(order_date, '%M') "
        "ORDER BY MONTH(order_date)",
        (year,), fetchall=True) or []
    month_names = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
                   'August', 'September', 'October', 'November', 'December']
    by_month = {int(r['month_number']): r for r in monthly_rows}
    monthly = []
    for i, name in enumerate(month_names, start=1):
        row = by_month.get(i)
        monthly.append({
            'month_number': i,
            'month_name': name,
            'total_orders': int(row['total_orders']) if row else 0,
            'total_revenue': float(row['total_revenue']) if row else 0.0,
        })

    cat_sales = query_db(
        "SELECT c.category_name, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity ELSE 0 END),0) AS qty, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity*oi.unit_price ELSE 0 END),0) AS revenue "
        "FROM categories c LEFT JOIN products p ON c.category_id = p.category_id "
        "LEFT JOIN order_items oi ON p.product_id = oi.product_id "
        "LEFT JOIN orders o ON oi.order_id = o.order_id" + date_sql +
        " GROUP BY c.category_id, c.category_name ORDER BY revenue DESC", date_params, fetchall=True)

    top = query_db(
        "SELECT p.product_name, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity ELSE 0 END),0) AS sold, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity*oi.unit_price ELSE 0 END),0) AS revenue "
        "FROM products p LEFT JOIN order_items oi ON p.product_id = oi.product_id "
        "LEFT JOIN orders o ON oi.order_id = o.order_id" + date_sql +
        " GROUP BY p.product_id, p.product_name ORDER BY sold DESC, revenue DESC LIMIT 10",
        date_params, fetchall=True)

    cust_summary = query_db(
        "SELECT u.full_name, u.email, COUNT(o.order_id) AS orders, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN o.total_amount ELSE 0 END),0) AS spent "
        "FROM users u LEFT JOIN orders o ON u.user_id = o.user_id" + date_sql +
        " WHERE u.role = 'customer' GROUP BY u.user_id, u.full_name, u.email ORDER BY spent DESC",
        date_params, fetchall=True)

    status_dist = query_db(
        "SELECT o.order_status, COUNT(*) AS c FROM orders o WHERE 1=1" + date_sql +
        " GROUP BY o.order_status", date_params, fetchall=True)

    summary = query_db(
        "SELECT COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN o.total_amount ELSE 0 END),0) AS order_value, "
        "COUNT(CASE WHEN o.order_status <> 'Cancelled' THEN 1 END) AS orders, "
        "COALESCE(SUM(CASE WHEN pay.payment_status = 'Paid' THEN pay.amount ELSE 0 END),0) AS collected, "
        "COALESCE(SUM(CASE WHEN pay.payment_status = 'Pending' THEN pay.amount ELSE 0 END),0) AS pending "
        "FROM orders o LEFT JOIN payments pay ON o.order_id = pay.order_id WHERE 1=1" + date_sql,
        date_params, fetchone=True)

    return render_template('admin/reports.html', daily=daily or [], monthly=monthly, year=year,
                           cat_sales=cat_sales or [], top=top or [], cust_summary=cust_summary or [],
                           status_dist=status_dist or [], summary=summary,
                           date_from=date_from, date_to=date_to)


@admin_bp.route('/reports/export')
@admin_required
def reports_export():
    # Export respects the same date filters as the report page.
    date_from = _clean_date(request.args.get('date_from'))
    date_to = _clean_date(request.args.get('date_to'))
    query = ("SELECT o.order_id, u.full_name, o.order_date, o.subtotal, o.delivery_charge, "
             "o.total_amount, o.order_status, p.payment_method, p.payment_status "
             "FROM orders o JOIN users u ON o.user_id = u.user_id "
             "LEFT JOIN payments p ON o.order_id = p.order_id WHERE 1=1")
    params = []
    if date_from:
        query += " AND DATE(o.order_date) >= %s"
        params.append(date_from)
    if date_to:
        query += " AND DATE(o.order_date) <= %s"
        params.append(date_to)
    query += " ORDER BY o.order_date DESC, o.order_id DESC"
    rows = query_db(query, params, fetchall=True)

    buf = io.StringIO()
    writer = csv.writer(buf)
    header = ['Order ID', 'Customer', 'Order Date', 'Subtotal', 'Delivery Charge',
              'Total Amount', 'Order Status', 'Payment Method', 'Payment Status']
    writer.writerow(header)
    for r in rows:
        writer.writerow([r['order_id'], r['full_name'], r['order_date'], r['subtotal'],
                         r['delivery_charge'], r['total_amount'], r['order_status'],
                         r['payment_method'] or '', r['payment_status'] or ''])
    filename = 'sales_report.csv'
    if date_from or date_to:
        filename = 'sales_report_{}_{}.csv'.format(date_from or 'start', date_to or 'end')
    return send_file(io.BytesIO(buf.getvalue().encode('utf-8')),
                     mimetype='text/csv', as_attachment=True, download_name=filename)
