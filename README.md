# ShopSphere - Online Shopping Management System

A complete, database-driven e-commerce web application built with Flask and MySQL.
Designed as a second-year engineering DBMS mini-project.

## Features

- Customer: register, login, browse/search/filter products, cart, wishlist, checkout, orders, tracking, profile.
- Admin: dashboard with KPIs and charts, product/category/inventory/order/customer/payment management, sales reports with CSV export.
- Real MySQL database with views, stored procedure, trigger, indexes and transactions.

## Tech Stack

- Python 3.11+, Flask 3.x, Jinja2
- MySQL 8.0+
- Bootstrap 5, Chart.js (CDN)
- mysql-connector-python, Werkzeug, python-dotenv

## Prerequisites

1. Python 3.11 or newer.
2. MySQL Server 8.0 or newer running locally.
3. VS Code (optional).

## Installation

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Database Setup

1. Copy `.env.example` to `.env` and fill in MySQL credentials.
2. Run:

```bash
python setup_db.py
```

This creates the database, tables, views, stored procedure, trigger, and sample data.

## Run

```bash
python app.py
```

Open http://127.0.0.1:5000

## Demo Credentials

- Admin: admin@shopsphere.com / Admin@123
- Customer: customer@shopsphere.com / Customer@123

(For local academic demonstration only.)

## Troubleshooting

- "MySQL Connection not available": ensure MySQL is running and `.env` credentials are correct.
- Re-run `python setup_db.py` to reset schema (data preserved if already seeded).
- Port in use: change port in app.py.