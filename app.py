import os
from datetime import datetime

from flask import Flask, render_template, session, request, redirect, url_for
from dotenv import load_dotenv

load_dotenv()

from config import Config

# Ensure the upload folder exists on hosts with a writable (possibly ephemeral) filesystem.
try:
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
except OSError:
    pass
from db import close_db, query_db
from flask_wtf.csrf import CSRFProtect

app = Flask(__name__)
app.config.from_object(Config)
csrf = CSRFProtect(app)

# Register blueprints
from routes.auth import auth_bp
from routes.customer import customer_bp
from routes.admin import admin_bp

app.register_blueprint(auth_bp)
app.register_blueprint(customer_bp)
app.register_blueprint(admin_bp)

app.teardown_appcontext(close_db)

# ---- Category presentation helpers ----
CATEGORY_ICONS = {
    'Electronics': 'bi-headphones',
    'Fashion': 'bi-bag-heart',
    'Home and Kitchen': 'bi-house-heart',
    'Books and Stationery': 'bi-journal-bookmark',
    'Sports and Fitness': 'bi-trophy',
    'Accessories': 'bi-watch',
}


def category_icon(name):
    return CATEGORY_ICONS.get(name, 'bi-grid')


# ---- Template helpers ----
@app.context_processor
def inject_globals():
    cart_count = 0
    wishlist_count = 0
    user = None
    nav_categories = []
    try:
        nav_categories = query_db(
            "SELECT category_id, category_name FROM categories ORDER BY category_name",
            fetchall=True) or []
    except Exception:
        pass
    if 'user_id' in session:
        try:
            user = query_db(
                "SELECT user_id, full_name, email, role FROM users WHERE user_id = %s",
                (session['user_id'],), fetchone=True)
            if user and user['role'] == 'customer':
                cart_count = query_db(
                    "SELECT COALESCE(SUM(quantity),0) AS c FROM cart WHERE user_id = %s",
                    (session['user_id'],), fetchone=True)['c']
                wishlist_count = query_db(
                    "SELECT COUNT(*) AS c FROM wishlist WHERE user_id = %s",
                    (session['user_id'],), fetchone=True)['c']
        except Exception:
            pass
    return {
        'cart_count': int(cart_count or 0),
        'wishlist_count': int(wishlist_count or 0),
        'current_user': user,
        'session': session,
        'category_icon': category_icon,
        'nav_categories': nav_categories,
    }


def _parse_datetime(value):
    if isinstance(value, datetime):
        return value
    if value:
        text = str(value).strip()[:19]
        for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d'):
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
    return None


@app.template_filter('currency')
def currency_filter(value):
    """Format a value as Indian Rupees, e.g. 2799 -> ₹2,799."""
    try:
        amount = float(value)
        if amount == int(amount):
            return "₹{:,.0f}".format(amount)
        return "₹{:,.2f}".format(amount)
    except (TypeError, ValueError):
        return value


@app.template_filter('discount_pct')
def discount_pct(original, selling):
    try:
        if original and original > selling:
            return int(round((1 - float(selling) / float(original)) * 100))
    except Exception:
        pass
    return 0


@app.template_filter('datetime_fmt')
def datetime_fmt(value):
    """Format a database timestamp as '20 Nov 2026, 3:30 PM'."""
    dt = _parse_datetime(value)
    if not dt:
        return value
    return "{} {}{}".format(dt.day, dt.strftime('%b %Y, '), dt.strftime('%I:%M %p').lstrip('0'))


@app.template_filter('date_fmt')
def date_fmt(value):
    """Format a database date as '20 Nov 2026'."""
    dt = _parse_datetime(value)
    if not dt:
        return value
    return "{} {}".format(dt.day, dt.strftime('%b %Y'))


# ---- Error handlers ----
@app.errorhandler(400)
def bad_request(e):
    return render_template('errors/400.html'), 400


@app.errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403


@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('errors/500.html'), 500


# ---- Home redirect ----
@app.route('/')
def index():
    return redirect(url_for('customer.home'))


if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.run(host='127.0.0.1', port=5000, debug=True)
