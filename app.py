import os
from flask import Flask, render_template, session, g, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

load_dotenv()

from config import Config
from db import close_db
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

# ---- Template helpers ----
@app.context_processor
def inject_globals():
    cart_count = 0
    wishlist_count = 0
    user = None
    if 'user_id' in session:
        try:
            from db import query_db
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
        'cart_count': cart_count,
        'wishlist_count': wishlist_count,
        'current_user': user,
        'session': session,
    }

@app.template_filter('currency')
def currency_filter(value):
    try:
        return "Rs. {:,.2f}".format(float(value))
    except (TypeError, ValueError):
        return value

@app.template_filter('discount_pct')
def discount_pct(original, selling):
    try:
        if original and original > selling:
            return int(round((1 - selling / original) * 100))
    except Exception:
        pass
    return 0

# ---- Error handlers ----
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