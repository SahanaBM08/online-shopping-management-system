# Project Report — ShopSphere 2.0
## Online Shopping Management System

**Course:** Database Management Systems — Mini Project
**Technology:** Python (Flask), MySQL 8.0, Jinja2, Bootstrap 5, vanilla JavaScript, Chart.js
**Date:** December 2026

---

## 1. Abstract

ShopSphere is an online shopping management system built around a relational MySQL database. It provides a customer storefront (catalogue, cart, wishlist, checkout, orders, invoices and profile) and a separate administrator panel (dashboard, products, categories, inventory, orders, customers, payments and sales reports with CSV export). The project demonstrates database design and programming concepts in a working application: normalised tables, primary and foreign keys, CHECK and UNIQUE constraints, indexes, views, a stored procedure, a trigger for stock auditing, and multi-statement transactions with row locking.

ShopSphere 2.0 is a refinement of the earlier version. It keeps the same database records, product IDs, order history and overall architecture, and improves the interface, product photography, security, database logic, automated tests and documentation.

---

## 2. Introduction

Online shopping systems manage products, customers, orders and payments, and must keep these records consistent under concurrent actions. A simple front end is not enough: the database must prevent negative stock, duplicate orders and incorrect revenue figures.

ShopSphere addresses this with:

- a normalised MySQL schema with referential integrity;
- a checkout transaction that re-checks stock and writes the order, items, payment, stock reduction and cart clearing atomically;
- cancellation and status update transactions that restore stock exactly once;
- reporting queries that exclude cancelled orders from revenue;
- a role-separated web interface with CSRF protection, hashed passwords and validated inputs.

---

## 3. Objectives

1. Design a normalised relational database (3NF) for an online shopping system.
2. Implement the schema in MySQL with keys, constraints and indexes.
3. Use SQL features beyond basic CRUD: views, a stored procedure, a trigger and transactions.
4. Build a clean, responsive customer storefront and admin panel with Flask.
5. Apply web security practices: authentication, role separation, CSRF tokens, parameterised queries, safe redirects and image validation.
6. Verify behaviour with automated tests on an isolated test database and visual checks in a real browser.

---

## 4. Scope

**Included:** customer registration and login, product browsing and filtering, product detail, cart, wishlist, checkout with Cash on Delivery or simulated online payment, order history and tracking timeline, invoice printing, cancellation, profile and addresses, admin dashboard with KPIs and charts, product/category/inventory management, order status management, customer and payment views, sales reports and CSV export.

**Not included:** real payment gateway, real shipping integration, product reviews, coupon engine, email notifications, a stored status-history table, and deployment automation. These are listed as future scope.

---

## 5. Existing system and refinements in ShopSphere 2.0

The first version already had the working Flask + MySQL application, schema and seed data. The refinement was done in place, without rebuilding or resetting the database.

### 5.1 Interface

- Introduced a design system in `static/css/style.css`: primary indigo `#4338CA`, dark indigo `#312E81`, amber accent `#F59E0B`, neutral text `#111827`, secondary text `#6B7280`, background `#F8FAFC`, surface white, border `#E5E7EB`, success `#15803D`, error `#DC2626`, Inter typography, consistent 8/10/12/16 px radii and soft shadows. No generic purple gradients or glass effects are used.
- Rebuilt the storefront header with a top information bar, brand mark, central search, wishlist/cart counters, account dropdown, category navigation, and a mobile layout that wraps search onto its own row.
- Rebuilt the home page: text hero with product photography mosaic, category cards with distinct icons and counts, Featured products, Latest arrivals (non-featured products, to avoid repeating featured items), Best sellers, and Special offers with discount badges.
- Rebuilt product cards with square local images, discount badge, category label, price, stock pill, add-to-cart button, wishlist button and details link.
- Rebuilt the catalogue with sidebar filters (category, price range, availability), sorting (newest, price low/high, best selling, biggest discount), active filter chips, result count, pagination and empty states.
- Rebuilt product detail as a two-column layout with a sticky image, price and savings, stock status, quantity stepper, add to cart, buy now, wishlist toggle, meta list (category, product ID, availability, delivery rule, payment options) and related products.
- Rebuilt cart and checkout: cart rows with +/− forms, remove buttons, line totals and a sticky summary; checkout with numbered sections, payment option cards (clearly labelled simulated where applicable) and a double-submit guard.
- Rebuilt orders and order detail with status/payment pills, thumbnails, totals, a four-step tracking timeline, cancellation with a custom confirmation dialog and a print-ready invoice.
- Rebuilt auth pages with a consistent two-panel layout and password show/hide buttons.
- Rebuilt the admin area with a dark sidebar (grouped into Overview, Catalogue, Sales, People), sticky top bar, off-canvas sidebar on smaller screens, six KPI cards with definitions, payment reconciliation cards, Chart.js bar and doughnut charts, and consistent panels, tables, filter bars and empty states across all modules.
- Added a shared `static/js/app.js` for CSRF token injection, flash toasts, confirmation modal, quantity steppers, password toggles, submit-once protection and the admin sidebar toggle.
- Replaced every `Rs. 1234.00` display with the `₹` currency filter and added date/time formatting filters.

### 5.2 Product images

- Replaced six reused category images with **36 unique product images**, one per product, stored in `static/images/products/` with descriptive slugs, square-cropped to 800×800 progressive JPEGs (folder about 1.2 MB).
- Generated all images originally for this project; sources and the ID-to-file list are recorded in `docs/IMAGE_CREDITS.md`.
- Updated the live database (`image_path` and product descriptions), `setup_db.py` and `database/seed.sql`; removed `cat1.jpg`–`cat6.jpg` after confirming no references remained.
- Reviewed all 36 images on a 6×6 contact sheet to confirm each image matches its product.

### 5.3 Database fixes

- Fixed `product_sales_summary` and all dashboard/report queries that counted items from cancelled orders. Cancelled orders are excluded from units sold, revenue, top products and category sales. The live view was replaced.
- Dashboard KPIs now use explicit single-purpose SQL definitions (order value, orders, customers, active products, pending orders, low stock, collected payments, pending payments, cancelled value and count).
- The monthly sales data is filled for all 12 months, using the stored procedure results.
- Order status distribution shows all five statuses.
- Admin orders list joins the payments table so payment status and method are visible.
- Reports use consistent date filters and fixed summary queries; CSV export respects the same date filters and includes the range in the file name.
- Checkout and cancellation were made explicitly transactional with `FOR UPDATE` row locks and rollback handling.

### 5.4 Security and validation

- Customer and admin logins are separated; an admin cannot log in through the customer form and a customer cannot use the admin form. Admin routes require the admin role.
- Registration handles duplicate-email races (`IntegrityError`) and validates name, email format, 10-digit phone, password length and confirmation.
- Redirects accept only local paths (`/...` but not `//...`), blocking open redirects.
- All POST forms are protected by Flask-WTF CSRF tokens injected by `app.js` (and verified in a dedicated test).
- Cart quantity updates use signed +/- deltas clamped to available stock; out-of-stock items are blocked or removed.
- Checkout re-reads prices and stock inside the transaction and accepts only the three defined payment methods.
- Profile updates validate 10-digit phone numbers and 6-digit PIN codes.
- Admin image uploads are limited to JPG, PNG, GIF and WEBP, validated with Pillow `Image.verify()` and stored with UUID names.
- A 400 error page was added alongside 403, 404 and 500 pages.

---

## 6. System architecture

ShopSphere uses a classic three-layer structure:

```
Browser (HTML + CSS + Bootstrap + app.js + Chart.js)
        |
        v
Flask application (app.py)
  ├── routes/auth.py      authentication, registration, logout
  ├── routes/customer.py  storefront, cart, wishlist, checkout, orders, profile, invoice
  └── routes/admin.py     dashboard, catalogue, inventory, orders, payments, reports, CSV
        |
        v
db.py (mysql-connector-python, dictionary cursors, transactions)
        |
        v
MySQL 8.0 (shopsphere_db) — tables, constraints, indexes, views, procedure, trigger
```

- Templates are Jinja2 with a shared `templates/base.html` (storefront) and `templates/admin/base_admin.html` (admin).
- A context processor supplies cart count, wishlist count, current user and navigation categories.
- Business helpers (currency, date/time formatting, category icons) are registered on the Flask app.
- Configuration is read from environment variables (`.env`), with defaults for local development.

---

## 7. Database design summary

Ten tables: `users`, `addresses`, `categories`, `products`, `cart`, `wishlist`, `orders`, `order_items`, `payments`, `inventory_log`. The full design, constraints, views, procedure, trigger and transaction flows are documented in `docs/DATABASE_DESIGN.md`; the ER diagram is in `docs/ER_DIAGRAM.md`.

Key design decisions:

- `orders` stores the delivery address and phone as a snapshot, so later profile edits do not alter past orders.
- `order_items.unit_price` stores the price at purchase time; price changes to a product do not change historical order values.
- `payments.order_id` is unique, enforcing one payment per order.
- `cart` and `wishlist` enforce one row per (user, product).
- `orders.user_id` and `order_items.product_id` use `ON DELETE RESTRICT` to preserve order history, while customer-owned ephemeral rows (cart, wishlist, addresses) cascade.
- Derived sales figures exclude cancelled orders in both views and reporting queries.

### Transactions

1. **Checkout** — lock cart and product rows, validate active/stock, compute totals from database prices, insert order and items, reduce stock with a guarded update, insert payment, clear cart, commit; roll back on any failure.
2. **Customer cancellation** — lock the order row, verify ownership and status, restore stock once, set order and payment to Cancelled, commit.
3. **Admin status change** — lock the order row, enforce the allowed transition map, restore stock and cancel payment when cancelling, mark COD payment Paid when delivered, commit.

---

## 8. Modules

### 8.1 Customer

| Page | Main behaviour |
|---|---|
| Home | Hero, categories with counts, featured (8), latest non-featured (8), best sellers (8, by non-cancelled units sold), offers (4, largest discount) |
| Catalogue | Search (name/description), category, min/max price, stock filter, five sort options, active filter chips, 12 per page |
| Product detail | Local image, pricing and savings, stock pill, quantity stepper up to stock, add to cart, buy now, wishlist, meta list, related products |
| Cart | Quantity +/− forms, remove, subtotal, delivery (₹49 below ₹500, free above), grand total |
| Checkout | Delivery form (validated PIN/phone), save-address option, three payment options, order summary, double-submit guard |
| Orders | Cards with thumbnails, status and payment pills, totals, view/invoice/cancel |
| Order detail | Items, totals, tracking timeline, delivery address, payment details, invoice and cancel |
| Invoice | Standalone print-friendly invoice with print/save-as-PDF button |
| Profile | Personal info, password change, addresses (add/delete, default), recent orders |
| Wishlist | Grid of saved products with move-to-cart or remove |
| Auth | Separate customer login, register and admin login pages |

### 8.2 Admin

| Page | Main behaviour |
|---|---|
| Dashboard | Six KPIs with definitions, payment reconciliation, 12-month revenue bar chart, order status doughnut, top products, low stock alerts, recent orders |
| Products | Search by name, category/status filter, add/edit form with image upload and featured/active flags, activate/deactivate with confirmation |
| Categories | Add category, inline edit and save, delete only when empty (button disabled and server check) |
| Inventory | Active products sorted by stock, out/low-stock counts, search, inline stock update with non-negative validation |
| Orders | Search by order ID or customer name, status filter, date range, items preview, payment info, link to detail |
| Order detail | Items, totals, customer and delivery details, payment panel, status update restricted to allowed next statuses |
| Customers | List with order count and non-cancelled spend; detail page with full order history |
| Payments | Reconciliation totals, status filter, payment list linked to orders |
| Reports | Date filter; summary cards; daily sales; calendar-year monthly sales; category sales; top products; status distribution; customer summary; CSV export with the same date filters |

---

## 9. Security measures

| Risk | Measure |
|---|---|
| SQL injection | Parameterised queries (`%s`) through `query_db`/`execute_many` |
| Cross-site request forgery | Flask-WTF CSRF on all POST requests; hidden token injected into forms by `app.js`; test confirms 400 without a token |
| Password disclosure | Werkzeug scrypt password hashes; passwords never stored in plain text |
| Broken access control | `login_required` on customer routes; `admin_required` on all admin routes; order/invoice queries filter by `user_id` |
| Role confusion | Separate customer and admin login pages; admin credentials are rejected on the customer login and vice versa |
| Open redirects | `next` values must start with `/` and must not start with `//` |
| Price and stock tampering | Checkout ignores client prices and uses database prices inside a locked transaction |
| Malicious uploads | Extension allow-list, Pillow image verification, UUID file names, 5 MB request limit |
| Overselling / duplicate orders | Row locks (`FOR UPDATE`) on cart and product rows, guarded stock decrement, atomic rollback |
| Account enumeration / error leaks | Generic "Invalid email or password" message; custom error pages for 400, 403, 404, 500 |

---

## 10. Testing and results

See `docs/TEST_REPORT.md` for the full evidence.

- **Automated:** 31 pytest tests (29 Flask test-client + 2 Playwright browser E2E) passed on 20 December 2026 against an isolated test database (`shopsphere_test_db`) recreated from the schema and setup script. Tests cover storefront rendering, search/filter/sort, 36 unique optimised images, registration validation and duplicate email, role-separated login, admin access control, CSRF, profile/password changes, cart operations and stock caps, open-redirect blocking, wishlist operations, checkout (online payment, COD delivery charge), stock rollback on failure, cancellation restoring stock once, shipped-order protection, cross-customer order isolation, admin status transitions, COD payment becoming Paid on delivery, admin cancellation, dashboard KPI values against SQL, the sales view excluding cancelled orders, product CRUD with fake and real image uploads, category CRUD and delete protection, inventory validation, admin page rendering, report/CSV date filters and payments display.
- **Manual browser checks:** performed in the packaged Chromium browser at 1440, 1280, 768 and 390 px widths. Pages checked included home, products, customer and admin login, product detail, cart, checkout, orders, order detail, profile, admin dashboard and date-filtered sales reports. No page-level horizontal overflow was found at the tested widths, charts rendered for the 12-month and status data, and no console errors were recorded. Live dashboard figures verified: order value ₹34,334, 10 orders, 5 customers, 36 active products, 2 pending orders, 5 low-stock items, collected payments ₹33,038, pending payments ₹1,296, cancelled orders ₹1,048.

### What was not verified

Firefox, Safari and physical mobile devices were not tested; no automated accessibility audit was run; browser write flows other than login were exercised through the test client rather than the browser UI; load and concurrency stress tests were not performed.

---

## 11. Limitations

- Online payments are simulated; no payment gateway is integrated.
- Order tracking presents the current status on a four-step timeline; the schema does not store a status history table with timestamps per stage.
- The monthly sales table on the reports page is for the full current calendar year and is labelled as independent of the date filter.
- Product images are AI-generated illustrative photos for academic use, not photos of branded products.
- Sessions use Flask's default cookie session; a production deployment would add HTTPS, secure cookie settings and stronger secret management.

---

## 12. Future scope

- Real payment gateway and email/SMS order notifications.
- Order status history table with timestamps and admin remarks.
- Product reviews and ratings with moderation.
- Coupon and promotion rules stored in the database.
- Pagination for admin lists and server-side caching for reports.
- Deployment with a production WSGI server, HTTPS and a managed database backup schedule.
- Automated accessibility (axe) and cross-browser (Playwright) checks in CI.

---

## 13. Conclusion

ShopSphere 2.0 shows how database concepts — normalisation, constraints, indexes, views, stored procedures, triggers and transactions — work together in a complete web application. The checkout, cancellation and status-change transactions protect stock and payment consistency, the reporting queries give correct non-cancelled revenue figures, and the refined interface makes the storefront and admin panel clear and usable on desktop, tablet and mobile widths. Automated tests on an isolated database confirmed the main behaviours, and direct browser checks confirmed layout, charts and clean consoles at four screen widths.

---

## 14. References

1. MySQL 8.0 Reference Manual — InnoDB, constraints, views, stored programs, triggers, locking reads.
2. Flask documentation — blueprints, sessions, templates, error handlers.
3. Flask-WTF documentation — CSRF protection.
4. Werkzeug documentation — password hashing.
5. Bootstrap 5.3 documentation — grid, components and utilities.
6. Chart.js documentation — bar and doughnut charts.
7. Pillow documentation — image verification and processing.
