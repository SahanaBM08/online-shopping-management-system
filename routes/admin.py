from flask import Blueprint, render_template, request, redirect, url_for, session, flash, g, send_file
from werkzeug.utils import secure_filename
from db import query_db, get_db
import os, csv, io
from config import Config

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session or session.get('user_role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('auth.admin_login'))
        return f(*args, **kwargs)
    return wrapper


@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    kpis = {}
    kpis['revenue'] = query_db(
        "SELECT COALESCE(SUM(total_amount),0) AS v FROM orders WHERE order_status <> 'Cancelled'", fetchone=True)['v']
    kpis['orders'] = query_db("SELECT COUNT(*) AS v FROM orders", fetchone=True)['v']
    kpis['customers'] = query_db("SELECT COUNT(*) AS v FROM users WHERE role = 'customer'", fetchone=True)['v']
    kpis['products'] = query_db("SELECT COUNT(*) AS v FROM products WHERE is_active = 1", fetchone=True)['v']
    kpis['pending'] = query_db("SELECT COUNT(*) AS v FROM orders WHERE order_status = 'Pending'", fetchone=True)['v']
    kpis['lowstock'] = query_db("SELECT COUNT(*) AS v FROM products WHERE stock_quantity <= 5 AND is_active = 1", fetchone=True)['v']

    # monthly sales for current year
    monthly = query_db("CALL get_monthly_sales(2026)", fetchall=True)
    # CALL may return multiple result sets; fetchall on cursor already done by query_db? 
    # query_db uses single cursor.execute; CALL returns one result set. OK.

    # orders by status
    status_rows = query_db(
        "SELECT order_status, COUNT(*) AS c FROM orders GROUP BY order_status", fetchall=True)
    status_map = {r['order_status']: r['c'] for r in (status_rows or [])}

    # top selling products
    top_products = query_db(
        "SELECT p.product_name, COALESCE(SUM(oi.quantity),0) AS sold, "
        "COALESCE(SUM(oi.quantity*oi.unit_price),0) AS revenue "
        "FROM products p LEFT JOIN order_items oi ON p.product_id = oi.product_id "
        "LEFT JOIN orders o ON oi.order_id = o.order_id AND o.order_status <> 'Cancelled' "
        "GROUP BY p.product_id ORDER BY sold DESC LIMIT 5", fetchall=True)

    # recent orders
    recent = query_db(
        "SELECT o.order_id, o.order_date, o.total_amount, o.order_status, u.full_name "
        "FROM orders o JOIN users u ON o.user_id = u.user_id ORDER BY o.order_date DESC LIMIT 8",
        fetchall=True)

    # low stock list
    low_list = query_db(
        "SELECT product_id, product_name, stock_quantity FROM products "
        "WHERE stock_quantity <= 5 AND is_active = 1 ORDER BY stock_quantity ASC LIMIT 8", fetchall=True)

    return render_template('admin/dashboard.html', kpis=kpis, monthly=monthly or [],
                           status_map=status_map, top_products=top_products or [],
                           recent=recent or [], low_list=low_list or [])


# ---------- Products ----------
@admin_bp.route('/products')
@admin_required
def products():
    search = request.args.get('q', '').strip()
    category_id = request.args.get('category', '')
    status = request.args.get('status', '')
    query = ("SELECT p.*, c.category_name FROM products p JOIN categories c ON p.category_id = c.category_id WHERE 1=1")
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
    return render_template('admin/products.html', products=products_list, categories=categories,
                           search=search, category_id=category_id, status=status)


@admin_bp.route('/products/add', methods=['GET', 'POST'])
@admin_required
def product_add():
    categories = query_db("SELECT * FROM categories ORDER BY category_name", fetchall=True)
    if request.method == 'POST':
        name = request.form.get('product_name', '').strip()
        category_id = request.form.get('category_id', type=int)
        description = request.form.get('description', '').strip()
        original_price = request.form.get('original_price', type=float)
        selling_price = request.form.get('selling_price', type=float)
        stock = request.form.get('stock_quantity', type=int)
        is_featured = 1 if request.form.get('is_featured') else 0
        is_active = 1 if request.form.get('is_active', '1') == '1' else 0

        errors = []
        if not name:
            errors.append('Product name is required.')
        if not category_id:
            errors.append('Category is required.')
        if original_price is None or original_price < 0:
            errors.append('Original price must be non-negative.')
        if selling_price is None or selling_price < 0:
            errors.append('Selling price must be non-negative.')
        if stock is None or stock < 0:
            errors.append('Stock must be non-negative.')
        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin/product_form.html', categories=categories, product=request.form, mode='add')

        image_path = '/static/images/products/placeholder.jpg'
        file = request.files.get('image')
        if file and file.filename:
            filename = secure_filename(file.filename)
            ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
            if ext not in Config.ALLOWED_EXTENSIONS:
                flash('Invalid image type.', 'danger')
                return render_template('admin/product_form.html', categories=categories, product=request.form, mode='add')
            if not os.path.exists(Config.UPLOAD_FOLDER):
                os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
            save_name = f"prod_{int(__import__('time').time())}_{filename}"
            file.save(os.path.join(Config.UPLOAD_FOLDER, save_name))
            image_path = '/static/uploads/' + save_name

        query_db(
            "INSERT INTO products (category_id, product_name, description, original_price, selling_price, "
            "stock_quantity, image_path, is_featured, is_active) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (category_id, name, description, original_price, selling_price, stock, image_path, is_featured, is_active),
            commit=True)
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
        name = request.form.get('product_name', '').strip()
        category_id = request.form.get('category_id', type=int)
        description = request.form.get('description', '').strip()
        original_price = request.form.get('original_price', type=float)
        selling_price = request.form.get('selling_price', type=float)
        stock = request.form.get('stock_quantity', type=int)
        is_featured = 1 if request.form.get('is_featured') else 0
        is_active = 1 if request.form.get('is_active', '1') == '1' else 0

        errors = []
        if not name:
            errors.append('Product name is required.')
        if original_price is None or original_price < 0:
            errors.append('Original price must be non-negative.')
        if selling_price is None or selling_price < 0:
            errors.append('Selling price must be non-negative.')
        if stock is None or stock < 0:
            errors.append('Stock must be non-negative.')
        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin/product_form.html', categories=categories, product=request.form, mode='edit')

        image_path = product['image_path']
        file = request.files.get('image')
        if file and file.filename:
            filename = secure_filename(file.filename)
            ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
            if ext in Config.ALLOWED_EXTENSIONS:
                if not os.path.exists(Config.UPLOAD_FOLDER):
                    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
                save_name = f"prod_{int(__import__('time').time())}_{filename}"
                file.save(os.path.join(Config.UPLOAD_FOLDER, save_name))
                image_path = '/static/uploads/' + save_name

        query_db(
            "UPDATE products SET category_id=%s, product_name=%s, description=%s, original_price=%s, "
            "selling_price=%s, stock_quantity=%s, image_path=%s, is_featured=%s, is_active=%s "
            "WHERE product_id=%s",
            (category_id, name, description, original_price, selling_price, stock, image_path,
             is_featured, is_active, product_id), commit=True)
        flash('Product updated.', 'success')
        return redirect(url_for('admin.products'))
    return render_template('admin/product_form.html', categories=categories, product=product, mode='edit')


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
    except Exception as e:
        flash(f'Could not add category: {e}', 'danger')
    return redirect(url_for('admin.categories'))


@admin_bp.route('/categories/edit', methods=['POST'])
@admin_required
def category_edit():
    cid = request.form.get('category_id', type=int)
    name = request.form.get('category_name', '').strip()
    desc = request.form.get('description', '').strip()
    try:
        query_db("UPDATE categories SET category_name=%s, description=%s WHERE category_id=%s",
                 (name, desc, cid), commit=True)
        flash('Category updated.', 'success')
    except Exception as e:
        flash(f'Could not update: {e}', 'danger')
    return redirect(url_for('admin.categories'))


@admin_bp.route('/categories/delete/<int:category_id>', methods=['POST'])
@admin_required
def category_delete(category_id):
    cnt = query_db("SELECT COUNT(*) AS c FROM products WHERE category_id = %s", (category_id,), fetchone=True)['c']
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
    products_list = query_db(
        "SELECT p.product_id, p.product_name, p.stock_quantity, c.category_name "
        "FROM products p JOIN categories c ON p.category_id = c.category_id "
        "WHERE p.is_active = 1 ORDER BY p.stock_quantity ASC", fetchall=True)
    return render_template('admin/inventory.html', products=products_list)


@admin_bp.route('/inventory/update', methods=['POST'])
@admin_required
def inventory_update():
    pid = request.form.get('product_id', type=int)
    stock = request.form.get('stock_quantity', type=int)
    if stock is None or stock < 0:
        flash('Stock must be a non-negative number.', 'danger')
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
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    query = ("SELECT o.*, u.full_name, u.email FROM orders o JOIN users u ON o.user_id = u.user_id WHERE 1=1")
    params = []
    if search:
        query += " AND (o.order_id = %s OR u.full_name LIKE %s)"
        try:
            params.append(int(search))
        except ValueError:
            params.append(0)
        params.append(f'%{search}%')
    if status:
        query += " AND o.order_status = %s"
        params.append(status)
    if date_from:
        query += " AND DATE(o.order_date) >= %s"
        params.append(date_from)
    if date_to:
        query += " AND DATE(o.order_date) <= %s"
        params.append(date_to)
    query += " ORDER BY o.order_date DESC"
    orders_list = query_db(query, params, fetchall=True)
    for o in orders_list:
        o['items'] = query_db(
            "SELECT oi.quantity, pr.product_name FROM order_items oi JOIN products pr ON oi.product_id = pr.product_id "
            "WHERE oi.order_id = %s", (o['order_id'],), fetchall=True)
    return render_template('admin/orders.html', orders=orders_list, search=search, status=status,
                           date_from=date_from, date_to=date_to)


@admin_bp.route('/order/<int:order_id>')
@admin_required
def order_detail(order_id):
    order = query_db(
        "SELECT o.*, u.full_name, u.email, u.phone FROM orders o JOIN users u ON o.user_id = u.user_id "
        "WHERE o.order_id = %s", (order_id,), fetchone=True)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('admin.orders'))
    items = query_db(
        "SELECT oi.*, p.product_name, p.image_path FROM order_items oi JOIN products p ON oi.product_id = p.product_id "
        "WHERE oi.order_id = %s", (order_id,), fetchall=True)
    payment = query_db("SELECT * FROM payments WHERE order_id = %s", (order_id,), fetchone=True)
    return render_template('admin/order_detail.html', order=order, items=items, payment=payment)


@admin_bp.route('/order/update-status', methods=['POST'])
@admin_required
def order_update_status():
    order_id = request.form.get('order_id', type=int)
    new_status = request.form.get('status')
    valid = ['Pending', 'Confirmed', 'Shipped', 'Delivered', 'Cancelled']
    if new_status not in valid:
        flash('Invalid status.', 'danger')
        return redirect(url_for('admin.orders'))
    order = query_db("SELECT order_status FROM orders WHERE order_id = %s", (order_id,), fetchone=True)
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('admin.orders'))
    current = order['order_status']
    # enforce valid transitions
    transitions = {
        'Pending': ['Confirmed', 'Cancelled'],
        'Confirmed': ['Shipped', 'Cancelled'],
        'Shipped': ['Delivered'],
        'Delivered': [],
        'Cancelled': [],
    }
    if new_status not in transitions.get(current, []):
        flash(f'Cannot move order from {current} to {new_status}.', 'danger')
        return redirect(url_for('admin.order_detail', order_id=order_id))
    query_db("UPDATE orders SET order_status = %s WHERE order_id = %s", (new_status, order_id), commit=True)
    if new_status == 'Cancelled':
        # restore stock
        from db import get_db
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        try:
            conn.rollback()
            conn.start_transaction()
            cursor.execute("SELECT product_id, quantity FROM order_items WHERE order_id = %s", (order_id,))
            for it in cursor.fetchall():
                cursor.execute("UPDATE products SET stock_quantity = stock_quantity + %s WHERE product_id = %s",
                               (it['quantity'], it['product_id']))
            cursor.execute("UPDATE payments SET payment_status = 'Cancelled' WHERE order_id = %s", (order_id,))
            conn.commit()
        except Exception as e:
            conn.rollback()
            flash(f'Stock restore failed: {e}', 'danger')
        finally:
            cursor.close()
    flash('Order status updated.', 'success')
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
        "WHERE u.role = 'customer' GROUP BY u.user_id ORDER BY u.created_at DESC", fetchall=True)
    return render_template('admin/customers.html', customers=customers_list)


@admin_bp.route('/customer/<int:user_id>')
@admin_required
def customer_detail(user_id):
    customer = query_db("SELECT * FROM users WHERE user_id = %s AND role = 'customer'", (user_id,), fetchone=True)
    if not customer:
        flash('Customer not found.', 'danger')
        return redirect(url_for('admin.customers'))
    orders_list = query_db("SELECT * FROM orders WHERE user_id = %s ORDER BY order_date DESC", (user_id,), fetchall=True)
    return render_template('admin/customer_detail.html', customer=customer, orders=orders_list)


# ---------- Payments ----------
@admin_bp.route('/payments')
@admin_required
def payments():
    status = request.args.get('status', '')
    query = ("SELECT pay.*, o.order_id, o.order_date, u.full_name "
             "FROM payments pay JOIN orders o ON pay.order_id = o.order_id "
             "JOIN users u ON o.user_id = u.user_id WHERE 1=1")
    params = []
    if status:
        query += " AND pay.payment_status = %s"
        params.append(status)
    query += " ORDER BY pay.payment_date DESC"
    payments_list = query_db(query, params, fetchall=True)
    return render_template('admin/payments.html', payments=payments_list, status=status)


# ---------- Reports ----------
@admin_bp.route('/reports')
@admin_required
def reports():
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    # daily sales
    daily_query = ("SELECT DATE(order_date) AS d, COUNT(*) AS orders, COALESCE(SUM(total_amount),0) AS revenue "
                   "FROM orders WHERE order_status <> 'Cancelled'")
    params = []
    if date_from:
        daily_query += " AND DATE(order_date) >= %s"; params.append(date_from)
    if date_to:
        daily_query += " AND DATE(order_date) <= %s"; params.append(date_to)
    daily_query += " GROUP BY DATE(order_date) ORDER BY d DESC"
    daily = query_db(daily_query, params, fetchall=True)

    # monthly (current data)
    monthly = query_db("CALL get_monthly_sales(YEAR(CURDATE()))", fetchall=True)

    # category-wise sales
    cat_sales = query_db(
        "SELECT c.category_name, COALESCE(SUM(oi.quantity*oi.unit_price),0) AS revenue, "
        "COALESCE(SUM(oi.quantity),0) AS qty "
        "FROM categories c LEFT JOIN products p ON c.category_id = p.category_id "
        "LEFT JOIN order_items oi ON p.product_id = oi.product_id "
        "LEFT JOIN orders o ON oi.order_id = o.order_id AND o.order_status <> 'Cancelled' "
        "GROUP BY c.category_id ORDER BY revenue DESC", fetchall=True)

    # top selling
    top = query_db(
        "SELECT p.product_name, COALESCE(SUM(oi.quantity),0) AS sold, "
        "COALESCE(SUM(oi.quantity*oi.unit_price),0) AS revenue "
        "FROM products p LEFT JOIN order_items oi ON p.product_id = oi.product_id "
        "LEFT JOIN orders o ON oi.order_id = o.order_id AND o.order_status <> 'Cancelled' "
        "GROUP BY p.product_id ORDER BY sold DESC LIMIT 10", fetchall=True)

    # customer purchase summary
    cust_summary = query_db(
        "SELECT u.full_name, u.email, COUNT(o.order_id) AS orders, "
        "COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN o.total_amount ELSE 0 END),0) AS spent "
        "FROM users u LEFT JOIN orders o ON u.user_id = o.user_id "
        "WHERE u.role = 'customer' GROUP BY u.user_id ORDER BY spent DESC", fetchall=True)

    # order status distribution
    status_dist = query_db("SELECT order_status, COUNT(*) AS c FROM orders GROUP BY order_status", fetchall=True)

    total_revenue = query_db("SELECT COALESCE(SUM(total_amount),0) AS v FROM orders WHERE order_status <> 'Cancelled'", fetchone=True)['v']
    total_orders = query_db("SELECT COUNT(*) AS v FROM orders WHERE order_status <> 'Cancelled'", fetchone=True)['v']

    return render_template('admin/reports.html', daily=daily or [], monthly=monthly or [],
                           cat_sales=cat_sales or [], top=top or [], cust_summary=cust_summary or [],
                           status_dist=status_dist or [], total_revenue=total_revenue, total_orders=total_orders,
                           date_from=date_from, date_to=date_to)


@admin_bp.route('/reports/export')
@admin_required
def reports_export():
    rows = query_db(
        "SELECT o.order_id, u.full_name, o.order_date, o.total_amount, o.order_status, "
        "p.payment_method, p.payment_status FROM orders o JOIN users u ON o.user_id = u.user_id "
        "LEFT JOIN payments p ON o.order_id = p.order_id ORDER BY o.order_date DESC", fetchall=True)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(['Order ID', 'Customer', 'Date', 'Total', 'Status', 'Payment Method', 'Payment Status'])
    for r in rows:
        writer.writerow([r['order_id'], r['full_name'], r['order_date'], r['total_amount'],
                         r['order_status'], r['payment_method'], r['payment_status']])
    buf.seek(0)
    return send_file(io.BytesIO(buf.getvalue().encode('utf-8')),
                     mimetype='text/csv', as_attachment=True, download_name='sales_report.csv')