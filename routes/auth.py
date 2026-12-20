import re
import time

from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from mysql.connector import IntegrityError

from db import query_db

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

MAX_LOGIN_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 60


def _login_key(scope):
    return 'login_attempts_{}'.format(scope)


def _is_locked(scope):
    data = session.get(_login_key(scope))
    if not data:
        return False
    if data.get('locked_until', 0) > time.time():
        return True
    # lock expired: reset
    session.pop(_login_key(scope), None)
    return False


def _record_failure(scope):
    key = _login_key(scope)
    data = session.get(key) or {'count': 0, 'locked_until': 0}
    data['count'] = data.get('count', 0) + 1
    if data['count'] >= MAX_LOGIN_ATTEMPTS:
        data['locked_until'] = time.time() + LOGIN_LOCKOUT_SECONDS
    session[key] = data


def _reset_attempts(scope):
    session.pop(_login_key(scope), None)


def is_valid_email(email):
    return re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email) is not None


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        errors = []
        if not full_name:
            errors.append('Full name is required.')
        elif len(full_name) > 100:
            errors.append('Full name is too long.')
        if not is_valid_email(email):
            errors.append('Enter a valid email address.')
        elif len(email) > 150:
            errors.append('Email address is too long.')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if password != confirm:
            errors.append('Passwords do not match.')
        if phone and (not phone.isdigit() or len(phone) != 10):
            errors.append('Enter a valid 10-digit phone number.')

        if not errors:
            existing = query_db("SELECT user_id FROM users WHERE email = %s", (email,), fetchone=True)
            if existing:
                errors.append('Email is already registered.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('auth/register.html', form_data=request.form)

        password_hash = generate_password_hash(password)
        try:
            query_db(
                "INSERT INTO users (full_name, email, phone, password_hash, role) "
                "VALUES (%s,%s,%s,%s,'customer')",
                (full_name, email, phone or None, password_hash), commit=True)
        except IntegrityError:
            flash('Email is already registered.', 'danger')
            return render_template('auth/register.html', form_data=request.form)

        flash('Registration successful. Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html', form_data={})


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if _is_locked('customer'):
        flash('Too many failed attempts. Try again in a minute.', 'danger')
        return render_template('auth/login.html'), 429
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = query_db("SELECT * FROM users WHERE email = %s", (email,), fetchone=True)
        if user and user['role'] == 'customer' and check_password_hash(user['password_hash'], password):
            _reset_attempts('customer')
            session.clear()
            session['user_id'] = user['user_id']
            session['user_name'] = user['full_name']
            session['user_role'] = user['role']
            flash('Welcome back, ' + user['full_name'] + '!', 'success')
            return redirect(url_for('customer.home'))
        if user and user['role'] == 'admin' and check_password_hash(user['password_hash'], password):
            flash('Use the administrator login for admin accounts.', 'warning')
            return redirect(url_for('auth.admin_login'))
        _record_failure('customer')
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html')


@auth_bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if _is_locked('admin'):
        flash('Too many failed attempts. Try again in a minute.', 'danger')
        return render_template('auth/admin_login.html'), 429
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = query_db(
            "SELECT * FROM users WHERE email = %s AND role = 'admin'", (email,), fetchone=True)
        if user and check_password_hash(user['password_hash'], password):
            _reset_attempts('admin')
            session.clear()
            session['user_id'] = user['user_id']
            session['user_name'] = user['full_name']
            session['user_role'] = user['role']
            flash('Welcome, admin.', 'success')
            return redirect(url_for('admin.dashboard'))
        _record_failure('admin')
        flash('Invalid admin credentials.', 'danger')
    return render_template('auth/admin_login.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('customer.home'))
