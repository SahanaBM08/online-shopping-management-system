# ShopSphere — Online Shopping Management System

ShopSphere is a database-driven online shopping web application built with **Flask** and **MySQL** for a second-year engineering DBMS mini-project. It has a customer storefront and a separate admin panel, backed by a normalized relational schema with constraints, indexes, views, a stored procedure, a trigger and explicit ACID transactions.

This version (ShopSphere 2.0) keeps the original database records, product IDs, order history and architecture, and refines the interface, security, database logic, product imagery, tests and documentation.

---

## Features

### Customer storefront
- Register and log in (customer and admin logins are separated by role).
- Home page with hero, category tiles, featured products, latest arrivals, best sellers and special offers.
- Product catalogue with search, category, price range, availability filter, sorting (newest, price, best selling, discount), active filter chips and pagination.
- Product detail page with 1:1 product photography, quantity stepper, add to cart, buy now, wishlist toggle and related products.
- Shopping cart with +/- quantity controls, per-line totals and delivery charge calculation (₹49 below ₹500, free at ₹500 or above).
- Checkout with delivery details, three payment options (Cash on Delivery, simulated UPI, simulated card) and an order summary.
- Order confirmation, order history, order detail with tracking timeline, printable invoice (save as PDF) and cancellation for Pending or Confirmed orders.
- Wishlist and profile management (name, phone, password, saved addresses, recent orders).
- Clear empty states, flash toasts, accessible labels and visible keyboard focus.

### Admin panel
- Dashboard with six KPI cards, payment reconciliation cards, a 12-month sales bar chart, an orders-by-status doughnut chart, top selling products, low stock alerts and recent orders.
- Products: search/filter, add, edit, activate/deactivate, image upload validated with Pillow.
- Categories: add, edit, delete (blocked when the category still has products).
- Inventory: search, stock status and inline stock update.
- Orders: search by ID or customer, filter by status and date, view details, update status through allowed transitions (stock restore and payment updates are atomic).
- Customers: list with order count and non-cancelled spend; customer detail with order history.
- Payments: status filter, collected/pending/cancelled totals.
- Sales reports: date range filter applied consistently to summary cards, daily sales, category sales, top products, status distribution and customer summary; monthly sales table for the calendar year; CSV export that respects the same date filters.
- Responsive admin layout with an off-canvas sidebar on tablets and phones.

### Database and security
- MySQL 8 schema: 10 tables, foreign keys, CHECK constraints, unique constraints and 12 secondary indexes.
- Views `customer_order_summary` and `product_sales_summary` (cancelled orders are excluded from sales figures).
- Stored procedure `get_monthly_sales(year)` and trigger `trg_product_stock_update` that audits stock changes in `inventory_log`.
- Checkout runs in one transaction with `FOR UPDATE` row locks on cart and product rows; order items store the unit price at purchase time.
- Cancellation locks the order row with `FOR UPDATE`, restores stock once and marks the payment Cancelled.
- Parameterised SQL everywhere, CSRF protection on all POST forms (Flask-WTF), hashed passwords (Werkzeug scrypt), local-only redirect checks, role-separated login, explicit admin status transition rules and validated image uploads with random file names.

---

## Tech stack

- Python 3.11+ (tested with Python 3.13), Flask 3.1, Jinja2
- MySQL 8.0+, `mysql-connector-python`
- HTML5, CSS (custom design system on Bootstrap 5.3), vanilla JavaScript, Bootstrap Icons, Chart.js (CDN)
- Werkzeug, Flask-WTF, python-dotenv, Pillow
- pytest for automated tests

---

## Project structure

```
Online Shopping Management System/
├── app.py                     # Flask app factory, filters, error handlers, home redirect
├── config.py                  # Configuration from environment
├── db.py                      # MySQL connection helpers
├── setup_db.py                # Creates database, schema and sample data (re-runnable)
├── database/
│   ├── schema.sql             # Tables, indexes, views, stored procedure, trigger
│   └── seed.sql               # Sample data with references to local product images
├── routes/
│   ├── auth.py                # Customer/admin login, register, logout
│   ├── customer.py            # Storefront, cart, wishlist, checkout, orders, profile, invoice
│   └── admin.py               # Dashboard, products, categories, inventory, orders, reports
├── templates/                 # Jinja2 templates (storefront, admin, auth, errors, partials)
├── static/
│   ├── css/style.css          # Design system (palette, components, responsive rules)
│   ├── js/app.js              # CSRF injection, toasts, confirm modal, steppers, password toggles
│   ├── images/products/       # 36 unique optimised product images (800×800 JPEG)
│   └── uploads/               # Admin-uploaded product images (ignored by git)
├── tests/
│   ├── conftest.py            # Isolated test database + fixtures
│   └── test_app.py            # 29 pytest tests
├── docs/                      # Report, database design, ER diagram, viva, test report, demo guide
├── requirements.txt
├── .env.example
└── README.md
```

---

## Prerequisites

1. Python 3.11 or newer.
2. MySQL Server 8.0 or newer running locally (or in Docker) on port 3306.

---

## Installation and setup

```bash
python -m venv venv
venv\Scripts\activate          # Windows (use: source venv/bin/activate on Linux/macOS)
pip install -r requirements.txt
```

1. Copy `.env.example` to `.env` and set your MySQL credentials and a private `SECRET_KEY`.
2. Make sure MySQL is running and the credentials in `.env` work.
3. Create the schema and sample data:

```bash
python setup_db.py
```

`setup_db.py` creates the database named in `DB_NAME` (default `shopsphere_db`), runs `database/schema.sql`, and inserts the sample data only when the database has no users. It is safe to run again: existing data is not deleted or duplicated.

> The script ignores the hard-coded `CREATE DATABASE` / `USE` lines in `schema.sql` and uses `DB_NAME` from the environment, so it also works for a separate test database (`DB_NAME=shopsphere_test_db`).

## Run the application

```bash
python app.py
```

Open <http://127.0.0.1:5000>.

## Demo credentials

| Role | Email | Password |
|---|---|---|
| Admin | `admin@shopsphere.com` | `Admin@123` |
| Customer | `customer@shopsphere.com` | `Customer@123` |

These accounts exist only for local academic demonstration. Online payments are simulated; no real card or UPI data is collected.

---

## Business rules

- **Delivery charge:** ₹49 when the cart subtotal is below ₹500; free when the subtotal is ₹500 or more.
- **Low stock:** an active product with stock of 5 units or fewer.
- **Order value / revenue:** excludes orders with status `Cancelled`.
- **Payment status:** Cash on Delivery starts as `Pending` and becomes `Paid` when the admin marks the order `Delivered`. Simulated UPI and card payments start as `Paid`. Cancelling an order sets the payment to `Cancelled`.
- **Order status transitions:** `Pending → Confirmed | Cancelled`, `Confirmed → Shipped | Cancelled`, `Shipped → Delivered`; `Delivered` and `Cancelled` are final.
- **Cancellation:** customers can cancel orders in `Pending` or `Confirmed`; stock is restored exactly once inside a locked transaction.

---

## Testing

Tests use an isolated database, `shopsphere_test_db`. The fixture drops and recreates it from `schema.sql` + `setup_db.py` before the test session; the live `shopsphere_db` database is not modified by tests.

```bash
venv\Scripts\python -m pytest tests/test_app.py -q
```

Last local run (20 December 2026): **29 passed**. See `docs/TEST_REPORT.md` for the full list, environment and manual browser checks.

---

## Product images and credits

Every product has its own local image in `static/images/products/`, saved as an 800×800 JPEG (under 70 KB each). The 36 images were generated originally for this project with an AI image generator; no third-party stock photos were used. Details are in `docs/IMAGE_CREDITS.md`.

---

## Documentation

- `docs/PROJECT_REPORT.md` — full project report
- `docs/DATABASE_DESIGN.md` — schema, constraints, views, procedure, trigger, transactions
- `docs/ER_DIAGRAM.md` — ER diagram (Mermaid) and relationships
- `docs/TEST_REPORT.md` — automated and browser verification results
- `docs/VIVA_QUESTIONS.md` — viva questions with answers
- `docs/DEMO_GUIDE.md` — step-by-step demo script
- `docs/IMAGE_CREDITS.md` — product image list and generation notes

---

## Known limitations

- Online payments are simulated; there is no real payment gateway.
- Order tracking shows the current status on a four-step timeline; the schema does not store a separate status-history table.
- The monthly sales table on the reports page is always for the full current calendar year and is labelled as such; only the other report tables and CSV export use the date filter.
- Browser verification was done with the packaged Chromium browser; Firefox, Safari and physical mobile devices were not tested.
