import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app

app.config['TESTING'] = True
app.config['WTF_CSRF_ENABLED'] = False


def test_home():
    c = app.test_client()
    r = c.get('/')
    assert r.status_code in (200, 302)


def test_products():
    c = app.test_client()
    r = c.get('/products')
    assert r.status_code == 200


def test_admin_login_invalid():
    c = app.test_client()
    r = c.post('/auth/admin/login', data={'email': 'x@x.com', 'password': 'wrong'}, follow_redirects=True)
    assert r.status_code == 200
    assert 'Invalid admin credentials' in r.data.decode()


def test_customer_login_valid():
    c = app.test_client()
    r = c.post('/auth/login', data={'email': 'customer@shopsphere.com', 'password': 'Customer@123'}, follow_redirects=True)
    assert r.status_code == 200


def test_unauthorized_admin():
    c = app.test_client()
    r = c.get('/admin/dashboard')
    assert r.status_code == 302