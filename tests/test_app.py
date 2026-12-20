"""Automated tests for ShopSphere.

All write tests run on the isolated shopsphere_test_db database created by
tests/conftest.py. The live shopsphere_db is not changed by these tests.
"""
import csv
import io
import re
import uuid
from pathlib import Path

from PIL import Image
from werkzeug.security import check_password_hash

ROOT = Path(__file__).resolve().parents[1]
PASSWORD = "TestPass123"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def register_and_login(app, email=None, full_name="Test Shopper"):
    email = email or "shopper_{}@example.com".format(uuid.uuid4().hex[:10])
    c = app.test_client()
    r = c.post("/auth/register", data={
        "full_name": full_name, "email": email, "phone": "9876500001",
        "password": PASSWORD, "confirm_password": PASSWORD,
    }, follow_redirects=True)
    assert b"Registration successful" in r.data
    r = c.post("/auth/login", data={"email": email, "password": PASSWORD}, follow_redirects=True)
    assert b"Welcome back" in r.data
    return c, email


def add_to_cart(client, product_id, quantity=1):
    return client.post("/cart/add", data={"product_id": product_id, "quantity": quantity},
                       follow_redirects=True)


def place_order(client, payment_method="Cash on Delivery"):
    resp = client.post("/checkout", data={
        "address_line": "10 Test Street", "city": "Bengaluru", "state": "Karnataka",
        "pin_code": "560001", "phone": "9876500001", "payment_method": payment_method,
    })
    assert resp.status_code == 302, resp.get_data(as_text=True)[:500]
    match = re.search(r"/order/confirmation/(\d+)", resp.headers["Location"])
    assert match, resp.headers["Location"]
    return int(match.group(1))


def stock_of(cursor, product_id):
    cursor.execute("SELECT stock_quantity FROM products WHERE product_id = %s", (product_id,))
    return cursor.fetchone()["stock_quantity"]


# ---------------------------------------------------------------------------
# Storefront
# ---------------------------------------------------------------------------
def test_home_page_renders_storefront(client):
    r = client.get("/home")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "ShopSphere" in html
    assert "Shop by category" in html
    assert "Featured products" in html
    assert "Latest arrivals" in html
    assert "Best sellers" in html
    assert "cat1.jpg" not in html
    assert "Rs. " not in html


def test_products_catalogue_search_and_filters(client, db_cursor):
    r = client.get("/products")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    db_cursor.execute("SELECT COUNT(*) AS c FROM products WHERE is_active = 1")
    active_count = db_cursor.fetchone()["c"]
    assert "<strong>{}</strong> product".format(active_count) in html

    r = client.get("/products?q=headphones")
    html = r.get_data(as_text=True)
    assert "Wireless Bluetooth Headphones" in html
    assert "Running Shoes" not in html

    r = client.get("/products?q=zzzznotaproduct")
    html = r.get_data(as_text=True)
    assert "No products match your filters" in html

    r = client.get("/products?category=4&sort=price_low")
    html = r.get_data(as_text=True)
    assert "Programming in Python" in html
    assert "Wireless Bluetooth Headphones" not in html

    r = client.get("/products?min_price=5000&max_price=60000")
    html = r.get_data(as_text=True)
    assert "Laptop 15.6 inch" in html
    assert "Wireless Mouse" not in html

    r = client.get("/products?stock=out")
    assert r.status_code == 200
    assert "No products match your filters" in r.get_data(as_text=True)


def test_product_detail_and_missing_product(client):
    r = client.get("/product/1")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Wireless Bluetooth Headphones" in html
    assert "Add to cart" in html
    assert "/static/images/products/headphones.jpg" in html
    r = client.get("/product/99999")
    assert r.status_code == 302


def test_all_36_product_images_are_unique_local_and_optimised(db_cursor):
    db_cursor.execute("SELECT product_id, image_path FROM products ORDER BY product_id")
    rows = db_cursor.fetchall()
    assert len(rows) == 36
    paths = [row["image_path"] for row in rows]
    assert len(set(paths)) == 36, "Every product must have its own image"
    for row in rows:
        assert row["image_path"].startswith("/static/images/products/")
        assert "cat" not in row["image_path"].rsplit("/", 1)[-1]
        file_path = ROOT / row["image_path"].lstrip("/")
        assert file_path.exists(), "Missing image file: {}".format(file_path)
        assert file_path.stat().st_size < 150_000, "Image is too large: {}".format(file_path)
        with Image.open(file_path) as img:
            assert img.size == (800, 800)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------
def test_register_and_duplicate_email(app, db_cursor):
    email = "newuser_{}@example.com".format(uuid.uuid4().hex[:8])
    c = app.test_client()
    r = c.post("/auth/register", data={
        "full_name": "New User", "email": email, "phone": "9876512345",
        "password": "Secret123", "confirm_password": "Secret123",
    }, follow_redirects=True)
    html = r.get_data(as_text=True)
    assert "Registration successful" in html
    db_cursor.execute("SELECT full_name, role, phone FROM users WHERE email = %s", (email,))
    row = db_cursor.fetchone()
    assert row["full_name"] == "New User"
    assert row["role"] == "customer"

    r = c.post("/auth/register", data={
        "full_name": "New User", "email": email, "phone": "9876512345",
        "password": "Secret123", "confirm_password": "Secret123",
    }, follow_redirects=True)
    assert "Email is already registered" in r.get_data(as_text=True)


def test_registration_validation_errors(app):
    c = app.test_client()
    r = c.post("/auth/register", data={
        "full_name": "", "email": "not-an-email", "phone": "123",
        "password": "123", "confirm_password": "456",
    })
    html = r.get_data(as_text=True)
    assert "Full name is required" in html
    assert "Enter a valid email address" in html
    assert "Password must be at least 6 characters" in html
    assert "Passwords do not match" in html
    assert "Enter a valid 10-digit phone number" in html


def test_login_is_role_separated(app):
    c = app.test_client()
    r = c.post("/auth/admin/login", data={
        "email": "customer@shopsphere.com", "password": "Customer@123",
    }, follow_redirects=True)
    assert "Invalid admin credentials" in r.get_data(as_text=True)

    r = c.post("/auth/login", data={
        "email": "admin@shopsphere.com", "password": "Admin@123",
    }, follow_redirects=False)
    assert r.status_code == 302
    assert "/auth/admin/login" in r.headers["Location"]

    r = c.post("/auth/login", data={
        "email": "customer@shopsphere.com", "password": "wrong-password",
    }, follow_redirects=True)
    assert "Invalid email or password" in r.get_data(as_text=True)


def test_admin_access_requires_admin_role(client, customer_client, admin_client):
    r = client.get("/admin/dashboard")
    assert r.status_code == 302
    assert "/auth/admin/login" in r.headers["Location"]

    r = customer_client.get("/admin/dashboard", follow_redirects=True)
    assert "Admin access required" in r.get_data(as_text=True)

    r = admin_client.get("/admin/dashboard")
    assert r.status_code == 200


def test_csrf_protection_rejects_post_without_token(app):
    app.config["WTF_CSRF_ENABLED"] = True
    try:
        c = app.test_client()
        r = c.post("/auth/login", data={"email": "customer@shopsphere.com", "password": "Customer@123"})
        assert r.status_code == 400
    finally:
        app.config["WTF_CSRF_ENABLED"] = False


def test_profile_update_and_password_change(app, db_cursor):
    c, email = register_and_login(app, full_name="Old Name")
    r = c.post("/profile", data={"action": "update_profile", "full_name": "New Name", "phone": "9123456780"},
               follow_redirects=True)
    assert "Profile updated" in r.get_data(as_text=True)
    db_cursor.execute("SELECT user_id, full_name, phone FROM users WHERE email = %s", (email,))
    row = db_cursor.fetchone()
    assert row["full_name"] == "New Name"
    assert row["phone"] == "9123456780"

    r = c.post("/profile", data={"action": "change_password", "current_password": "bad",
                                 "new_password": "NewPass456", "confirm_new_password": "NewPass456"},
               follow_redirects=True)
    assert "Current password is incorrect" in r.get_data(as_text=True)

    r = c.post("/profile", data={"action": "change_password", "current_password": PASSWORD,
                                 "new_password": "NewPass456", "confirm_new_password": "NewPass456"},
               follow_redirects=True)
    assert "Password changed successfully" in r.get_data(as_text=True)
    db_cursor.execute("SELECT password_hash FROM users WHERE user_id = %s", (row["user_id"],))
    assert check_password_hash(db_cursor.fetchone()["password_hash"], "NewPass456")

    c2 = app.test_client()
    r = c2.post("/auth/login", data={"email": email, "password": "NewPass456"}, follow_redirects=True)
    assert "Welcome back" in r.get_data(as_text=True)


# ---------------------------------------------------------------------------
# Cart and wishlist
# ---------------------------------------------------------------------------
def test_cart_add_update_remove_and_stock_cap(customer_client, app, db_cursor):
    c = app.test_client()
    c.post("/auth/login", data={"email": "customer@shopsphere.com", "password": "Customer@123"})
    db_cursor.execute("SELECT stock_quantity FROM products WHERE product_id = 4")
    stock = db_cursor.fetchone()["stock_quantity"]

    r = add_to_cart(c, 4, 2)
    assert "Added to cart" in r.get_data(as_text=True)
    db_cursor.execute("SELECT cart_id, quantity FROM cart WHERE user_id = 2 AND product_id = 4")
    item = db_cursor.fetchone()
    assert item["quantity"] == 2

    c.post("/cart/update", data={"cart_id": item["cart_id"], "delta": 1}, follow_redirects=True)
    db_cursor.execute("SELECT quantity FROM cart WHERE cart_id = %s", (item["cart_id"],))
    assert db_cursor.fetchone()["quantity"] == 3

    c.post("/cart/update", data={"cart_id": item["cart_id"], "delta": -1}, follow_redirects=True)
    db_cursor.execute("SELECT quantity FROM cart WHERE cart_id = %s", (item["cart_id"],))
    assert db_cursor.fetchone()["quantity"] == 2

    # Adding more than stock must be capped at the available stock.
    add_to_cart(c, 4, stock + 50)
    db_cursor.execute("SELECT quantity FROM cart WHERE cart_id = %s", (item["cart_id"],))
    assert db_cursor.fetchone()["quantity"] == stock

    r = c.post("/cart/remove", data={"cart_id": item["cart_id"]}, follow_redirects=True)
    assert "Item removed from cart" in r.get_data(as_text=True)
    db_cursor.execute("SELECT COUNT(*) AS c FROM cart WHERE cart_id = %s", (item["cart_id"],))
    assert db_cursor.fetchone()["c"] == 0


def test_open_redirect_is_blocked(customer_client):
    r = customer_client.post("/cart/add", data={
        "product_id": 22, "quantity": 1, "next": "https://evil.example.com/phish",
    })
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/cart")


def test_wishlist_toggle_and_move_to_cart(customer_client, db_cursor):
    r = customer_client.post("/wishlist/toggle", data={"product_id": 3}, follow_redirects=True)
    assert "Added to wishlist" in r.get_data(as_text=True)
    db_cursor.execute("SELECT COUNT(*) AS c FROM wishlist WHERE user_id = 2 AND product_id = 3")
    assert db_cursor.fetchone()["c"] == 1

    r = customer_client.post("/wishlist/add-to-cart", data={"product_id": 3}, follow_redirects=True)
    assert "Moved to cart" in r.get_data(as_text=True)
    db_cursor.execute("SELECT COUNT(*) AS c FROM wishlist WHERE user_id = 2 AND product_id = 3")
    assert db_cursor.fetchone()["c"] == 0
    db_cursor.execute("SELECT COUNT(*) AS c FROM cart WHERE user_id = 2 AND product_id = 3")
    assert db_cursor.fetchone()["c"] == 1

    # Clean up the cart row for later tests.
    db_cursor.execute("DELETE FROM cart WHERE user_id = 2")


# ---------------------------------------------------------------------------
# Checkout, orders and cancellation (transactional behaviour)
# ---------------------------------------------------------------------------
def test_checkout_online_payment_creates_order_and_reduces_stock(app, db_cursor):
    c, email = register_and_login(app)
    add_to_cart(c, 5, 2)   # 699 x 2
    add_to_cart(c, 7, 1)   # 499
    stock5 = stock_of(db_cursor, 5)
    stock7 = stock_of(db_cursor, 7)

    order_id = place_order(c, "Simulated UPI Payment")
    db_cursor.execute("SELECT * FROM orders WHERE order_id = %s", (order_id,))
    order = db_cursor.fetchone()
    assert float(order["subtotal"]) == 1897.00
    assert float(order["delivery_charge"]) == 0.00
    assert float(order["total_amount"]) == 1897.00
    assert order["order_status"] == "Pending"

    db_cursor.execute("SELECT * FROM payments WHERE order_id = %s", (order_id,))
    payment = db_cursor.fetchone()
    assert payment["payment_method"] == "Simulated UPI Payment"
    assert payment["payment_status"] == "Paid"
    assert float(payment["amount"]) == 1897.00

    assert stock_of(db_cursor, 5) == stock5 - 2
    assert stock_of(db_cursor, 7) == stock7 - 1
    db_cursor.execute("SELECT COUNT(*) AS c FROM order_items WHERE order_id = %s", (order_id,))
    assert db_cursor.fetchone()["c"] == 2

    db_cursor.execute("SELECT COUNT(*) AS c FROM cart WHERE user_id = (SELECT user_id FROM users WHERE email = %s)", (email,))
    assert db_cursor.fetchone()["c"] == 0

    r = c.get("/order/confirmation/{}".format(order_id))
    assert r.status_code == 200
    assert "Thank you, your order is placed" in r.get_data(as_text=True)


def test_checkout_cod_sets_pending_payment_and_delivery_charge(app, db_cursor):
    c, email = register_and_login(app)
    add_to_cart(c, 22, 1)  # 199
    order_id = place_order(c, "Cash on Delivery")
    db_cursor.execute("SELECT subtotal, delivery_charge, total_amount FROM orders WHERE order_id = %s", (order_id,))
    order = db_cursor.fetchone()
    assert float(order["subtotal"]) == 199.00
    assert float(order["delivery_charge"]) == 49.00
    assert float(order["total_amount"]) == 248.00
    db_cursor.execute("SELECT payment_status FROM payments WHERE order_id = %s", (order_id,))
    assert db_cursor.fetchone()["payment_status"] == "Pending"


def test_checkout_rolls_back_when_stock_disappears(app, db_cursor):
    c, email = register_and_login(app)
    db_cursor.execute("SELECT stock_quantity FROM products WHERE product_id = 24")
    original_stock = db_cursor.fetchone()["stock_quantity"]
    add_to_cart(c, 24, 1)
    # Simulate another buyer taking the last unit before checkout commits.
    db_cursor.execute("UPDATE products SET stock_quantity = 0 WHERE product_id = 24")
    try:
        db_cursor.execute("SELECT COUNT(*) AS c FROM orders")
        orders_before = db_cursor.fetchone()["c"]
        r = c.post("/checkout", data={
            "address_line": "1 Rollback Road", "city": "Pune", "state": "Maharashtra",
            "pin_code": "411001", "phone": "9876500002", "payment_method": "Cash on Delivery",
        }, follow_redirects=True)
        html = r.get_data(as_text=True)
        assert "Insufficient stock" in html
        db_cursor.execute("SELECT COUNT(*) AS c FROM orders")
        assert db_cursor.fetchone()["c"] == orders_before
        db_cursor.execute("SELECT stock_quantity FROM products WHERE product_id = 24")
        assert db_cursor.fetchone()["stock_quantity"] == 0
        db_cursor.execute("SELECT COUNT(*) AS c FROM cart WHERE user_id = (SELECT user_id FROM users WHERE email = %s)", (email,))
        assert db_cursor.fetchone()["c"] == 1  # cart untouched after rollback
    finally:
        db_cursor.execute("UPDATE products SET stock_quantity = %s WHERE product_id = 24", (original_stock,))
        db_cursor.execute("DELETE FROM cart WHERE product_id = 24")


def test_customer_cancel_restores_stock_once(app, db_cursor):
    c, email = register_and_login(app)
    stock_before = stock_of(db_cursor, 29)
    add_to_cart(c, 29, 2)
    order_id = place_order(c, "Cash on Delivery")
    assert stock_of(db_cursor, 29) == stock_before - 2

    r = c.post("/order/cancel", data={"order_id": order_id}, follow_redirects=True)
    assert "Order cancelled and stock restored" in r.get_data(as_text=True)
    db_cursor.execute("SELECT order_status FROM orders WHERE order_id = %s", (order_id,))
    assert db_cursor.fetchone()["order_status"] == "Cancelled"
    db_cursor.execute("SELECT payment_status FROM payments WHERE order_id = %s", (order_id,))
    assert db_cursor.fetchone()["payment_status"] == "Cancelled"
    assert stock_of(db_cursor, 29) == stock_before

    # A second cancellation request must not restore stock again.
    r = c.post("/order/cancel", data={"order_id": order_id}, follow_redirects=True)
    assert "cannot be cancelled" in r.get_data(as_text=True)
    assert stock_of(db_cursor, 29) == stock_before


def test_customer_cannot_cancel_shipped_order_or_see_other_orders(app, db_cursor):
    c, email = register_and_login(app)
    add_to_cart(c, 12, 1)
    order_id = place_order(c, "Cash on Delivery")
    db_cursor.execute("UPDATE orders SET order_status = 'Shipped' WHERE order_id = %s", (order_id,))
    r = c.post("/order/cancel", data={"order_id": order_id}, follow_redirects=True)
    assert "cannot be cancelled" in r.get_data(as_text=True)
    db_cursor.execute("SELECT order_status FROM orders WHERE order_id = %s", (order_id,))
    assert db_cursor.fetchone()["order_status"] == "Shipped"

    # Another customer's order must not be visible.
    r = c.get("/order/1", follow_redirects=True)
    assert "Order not found" in r.get_data(as_text=True)
    r = c.get("/invoice/1", follow_redirects=True)
    assert "Order not found" in r.get_data(as_text=True)


def test_customer_orders_page_and_order_detail(customer_client):
    r = customer_client.get("/orders")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Order" in html
    r = customer_client.get("/order/1")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Wireless Bluetooth Headphones" in html
    assert "Order tracking" in html
    r = customer_client.get("/invoice/1")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "INVOICE" in html
    assert "INV-00001" in html


# ---------------------------------------------------------------------------
# Admin operations
# ---------------------------------------------------------------------------
def test_admin_status_transitions_cod_paid_and_invalid_moves(app, admin_client, db_cursor):
    c, email = register_and_login(app)
    add_to_cart(c, 33, 1)
    order_id = place_order(c, "Cash on Delivery")

    r = admin_client.post("/admin/order/update-status", data={"order_id": order_id, "status": "Confirmed"},
                          follow_redirects=True)
    assert "Order status updated" in r.get_data(as_text=True)

    # Invalid transition: Confirmed -> Delivered.
    r = admin_client.post("/admin/order/update-status", data={"order_id": order_id, "status": "Delivered"},
                          follow_redirects=True)
    assert "Cannot move order from Confirmed to Delivered" in r.get_data(as_text=True)

    admin_client.post("/admin/order/update-status", data={"order_id": order_id, "status": "Shipped"})
    admin_client.post("/admin/order/update-status", data={"order_id": order_id, "status": "Delivered"})
    db_cursor.execute("SELECT order_status FROM orders WHERE order_id = %s", (order_id,))
    assert db_cursor.fetchone()["order_status"] == "Delivered"
    db_cursor.execute("SELECT payment_status FROM payments WHERE order_id = %s", (order_id,))
    assert db_cursor.fetchone()["payment_status"] == "Paid"

    # Delivered orders cannot move anywhere else.
    r = admin_client.post("/admin/order/update-status", data={"order_id": order_id, "status": "Cancelled"},
                          follow_redirects=True)
    assert "Cannot move order" in r.get_data(as_text=True)


def test_admin_cancel_restores_stock(app, admin_client, db_cursor):
    c, email = register_and_login(app)
    stock_before = stock_of(db_cursor, 34)
    add_to_cart(c, 34, 1)
    order_id = place_order(c, "Simulated Card Payment")
    assert stock_of(db_cursor, 34) == stock_before - 1

    r = admin_client.post("/admin/order/update-status", data={"order_id": order_id, "status": "Cancelled"},
                          follow_redirects=True)
    assert "Order status updated" in r.get_data(as_text=True)
    db_cursor.execute("SELECT payment_status FROM payments WHERE order_id = %s", (order_id,))
    assert db_cursor.fetchone()["payment_status"] == "Cancelled"
    assert stock_of(db_cursor, 34) == stock_before

    r = admin_client.post("/admin/order/update-status", data={"order_id": order_id, "status": "Cancelled"},
                          follow_redirects=True)
    assert "Cannot move order" in r.get_data(as_text=True)
    assert stock_of(db_cursor, 34) == stock_before


def test_admin_dashboard_kpis_use_explicit_sql(admin_client, db_cursor):
    r = admin_client.get("/admin/dashboard")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    db_cursor.execute("SELECT COALESCE(SUM(total_amount),0) AS v FROM orders WHERE order_status <> 'Cancelled'")
    order_value = float(db_cursor.fetchone()["v"])
    formatted = "\u20b9{:,.0f}".format(order_value)
    assert formatted in html
    db_cursor.execute("SELECT COALESCE(SUM(amount),0) AS v FROM payments WHERE payment_status = 'Paid'")
    collected = float(db_cursor.fetchone()["v"])
    assert "\u20b9{:,.0f}".format(collected) in html
    for month in ["January", "February", "March", "April", "May", "June", "July",
                  "August", "September", "October", "November", "December"]:
        assert month in html
    assert "Orders by status" in html
    assert "Monthly sales" in html


def test_product_sales_summary_view_excludes_cancelled_orders(db_cursor):
    db_cursor.execute("SELECT total_sold, total_revenue FROM product_sales_summary WHERE product_id = 31")
    wallet = db_cursor.fetchone()
    assert int(wallet["total_sold"]) == 0
    assert float(wallet["total_revenue"]) == 0
    db_cursor.execute("SELECT total_sold FROM product_sales_summary WHERE product_id = 1")
    assert int(db_cursor.fetchone()["total_sold"]) == 1


def test_admin_product_create_edit_and_image_validation(admin_client, db_cursor):
    r = admin_client.post("/admin/products/add", data={
        "product_name": "Test Gizmo", "category_id": "1", "description": "Created by an automated test.",
        "original_price": "500", "selling_price": "400", "stock_quantity": "7",
    }, content_type="multipart/form-data", follow_redirects=True)
    assert "Product added" in r.get_data(as_text=True)
    db_cursor.execute("SELECT * FROM products WHERE product_name = 'Test Gizmo'")
    product = db_cursor.fetchone()
    assert product is not None
    assert product["image_path"] == "/static/images/placeholder.jpg"
    pid = product["product_id"]

    # A fake image file must be rejected.
    r = admin_client.post("/admin/products/edit/{}".format(pid), data={
        "product_name": "Test Gizmo", "category_id": "1", "description": "Edited.",
        "original_price": "500", "selling_price": "450", "stock_quantity": "9", "is_active": "1",
        "image": (io.BytesIO(b"this is not an image"), "fake.jpg"),
    }, content_type="multipart/form-data", follow_redirects=True)
    assert "not a valid image" in r.get_data(as_text=True)

    # A real PNG image is accepted and stored with a random file name.
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), (67, 56, 202)).save(buf, format="PNG")
    buf.seek(0)
    r = admin_client.post("/admin/products/edit/{}".format(pid), data={
        "product_name": "Test Gizmo Pro", "category_id": "1", "description": "Edited product.",
        "original_price": "500", "selling_price": "450", "stock_quantity": "9", "is_active": "1",
        "image": (buf, "real.png"),
    }, content_type="multipart/form-data", follow_redirects=True)
    assert "Product updated" in r.get_data(as_text=True)
    db_cursor.execute("SELECT product_name, selling_price, image_path FROM products WHERE product_id = %s", (pid,))
    updated = db_cursor.fetchone()
    assert updated["product_name"] == "Test Gizmo Pro"
    assert updated["image_path"].startswith("/static/uploads/prod_")
    uploaded = ROOT / updated["image_path"].lstrip("/")
    assert uploaded.exists()

    # Clean up the test product and its uploaded image.
    uploaded.unlink(missing_ok=True)
    db_cursor.execute("DELETE FROM products WHERE product_id = %s", (pid,))


def test_admin_category_crud_and_delete_protection(admin_client, db_cursor):
    name = "Test Category {}".format(uuid.uuid4().hex[:6])
    admin_client.post("/admin/categories/add", data={"category_name": name, "description": "Temp"}, follow_redirects=True)
    db_cursor.execute("SELECT category_id FROM categories WHERE category_name = %s", (name,))
    row = db_cursor.fetchone()
    assert row is not None
    cid = row["category_id"]

    new_name = name + " Updated"
    admin_client.post("/admin/categories/edit", data={"category_id": cid, "category_name": new_name, "description": "Temp 2"})
    db_cursor.execute("SELECT category_name, description FROM categories WHERE category_id = %s", (cid,))
    assert db_cursor.fetchone()["category_name"] == new_name

    admin_client.post("/admin/categories/delete/{}".format(cid), follow_redirects=True)
    db_cursor.execute("SELECT COUNT(*) AS c FROM categories WHERE category_id = %s", (cid,))
    assert db_cursor.fetchone()["c"] == 0

    # Category 1 has products and must not be deleted.
    r = admin_client.post("/admin/categories/delete/1", follow_redirects=True)
    assert "Cannot delete a category that contains products" in r.get_data(as_text=True)
    db_cursor.execute("SELECT COUNT(*) AS c FROM categories WHERE category_id = 1")
    assert db_cursor.fetchone()["c"] == 1


def test_admin_inventory_update_and_validation(admin_client, db_cursor):
    original = stock_of(db_cursor, 22)
    r = admin_client.post("/admin/inventory/update", data={"product_id": 22, "stock_quantity": original + 5},
                          follow_redirects=True)
    assert "Stock updated" in r.get_data(as_text=True)
    assert stock_of(db_cursor, 22) == original + 5

    r = admin_client.post("/admin/inventory/update", data={"product_id": 22, "stock_quantity": -3},
                          follow_redirects=True)
    assert "non-negative" in r.get_data(as_text=True)
    assert stock_of(db_cursor, 22) == original + 5
    db_cursor.execute("UPDATE products SET stock_quantity = %s WHERE product_id = 22", (original,))


def test_admin_pages_render(admin_client):
    for path in ["/admin/products", "/admin/products/add", "/admin/products/edit/1",
                 "/admin/categories", "/admin/inventory", "/admin/orders", "/admin/order/1",
                 "/admin/customers", "/admin/customer/2", "/admin/payments",
                 "/admin/reports", "/admin/reports?date_from=2026-11-01&date_to=2026-11-30"]:
        r = admin_client.get(path)
        assert r.status_code == 200, path


def test_reports_and_csv_export_respect_date_filters(admin_client, db_cursor):
    r = admin_client.get("/admin/reports?date_from=2026-11-01&date_to=2026-11-30")
    assert r.status_code == 200
    assert "Showing 2026-11-01 to 2026-11-30" in r.get_data(as_text=True)

    r = admin_client.get("/admin/reports/export?date_from=2026-11-01&date_to=2026-11-30")
    assert r.status_code == 200
    assert "sales_report_2026-11-01_2026-11-30.csv" in r.headers["Content-Disposition"]
    rows = list(csv.DictReader(io.StringIO(r.get_data(as_text=True))))
    assert len(rows) > 0
    for row in rows:
        assert row["Order Date"][:10] >= "2026-11-01"
        assert row["Order Date"][:10] <= "2026-11-30"
    db_cursor.execute(
        "SELECT COUNT(*) AS c FROM orders WHERE DATE(order_date) BETWEEN '2026-11-01' AND '2026-11-30'")
    assert len(rows) == db_cursor.fetchone()["c"]

    # A narrow range returns only matching orders.
    r = admin_client.get("/admin/reports/export?date_from=2026-11-25&date_to=2026-11-25")
    rows = list(csv.DictReader(io.StringIO(r.get_data(as_text=True))))
    db_cursor.execute("SELECT COUNT(*) AS c FROM orders WHERE DATE(order_date) = '2026-11-25'")
    assert len(rows) == db_cursor.fetchone()["c"]

    # No date filter exports all orders.
    r = admin_client.get("/admin/reports/export")
    rows = list(csv.DictReader(io.StringIO(r.get_data(as_text=True))))
    db_cursor.execute("SELECT COUNT(*) AS c FROM orders")
    assert len(rows) == db_cursor.fetchone()["c"]
    assert "sales_report.csv" in r.headers["Content-Disposition"]


def test_admin_payments_and_orders_pages_show_payment_info(admin_client):
    r = admin_client.get("/admin/orders")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Simulated UPI Payment" in html
    r = admin_client.get("/admin/payments?status=Paid")
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    assert "Collected (Paid)" in html
