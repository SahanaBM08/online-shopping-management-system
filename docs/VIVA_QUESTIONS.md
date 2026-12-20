# Viva Questions and Answers — ShopSphere

Short, accurate answers based on the current implementation.

### 1. What is ShopSphere?
A database-driven online shopping web application built with Flask and MySQL. It has a customer storefront and an admin panel, and demonstrates database design, SQL features (views, stored procedure, trigger, transactions) and web security.

### 2. Which DBMS and storage engine are used and why?
MySQL 8.0 with InnoDB. InnoDB supports foreign keys, transactions, row-level locking with `FOR UPDATE` and crash recovery, which are needed for checkout and cancellation.

### 3. List the tables in the database.
`users`, `addresses`, `categories`, `products`, `cart`, `wishlist`, `orders`, `order_items`, `payments`, `inventory_log`.

### 4. How are customers and admins stored?
Both are rows in `users` with a `role` column (`customer` or `admin`). Login routes are separate, and admin routes check that the session role is `admin`.

### 5. Explain the main relationships.
A user has many addresses, cart rows, wishlist rows and orders. A category has many products. An order has many order items and exactly one payment (`payments.order_id` is unique). Each order item refers to one product. `inventory_log` records stock changes per product.

### 6. Why is `unit_price` stored in `order_items`?
It keeps the price at the time of purchase. If the product's selling price changes later, past order totals stay accurate.

### 7. Why does `orders` store the delivery address and phone?
So that editing or deleting a saved address in the profile does not change where an old order was delivered.

### 8. Is the database normalised?
Yes, the schema is in 3NF. Repeated data is separated into `order_items`, `addresses`, `cart` and `wishlist`; each non-key column depends on the key. Historical snapshots (`unit_price`, delivery address on orders) are stored deliberately.

### 9. What is the use of the two views?
- `customer_order_summary` summarises each customer's order count, total non-cancelled spend and last order date.
- `product_sales_summary` summarises units sold and revenue per product from non-cancelled orders.

### 10. What bug was fixed in `product_sales_summary`?
The old view counted order items from cancelled orders. It now uses `CASE WHEN o.order_status <> 'Cancelled' THEN ... ELSE 0 END`, so a cancelled order's item (for example the Leather Wallet in order 6) is no longer counted as sold. The test `test_product_sales_summary_view_excludes_cancelled_orders` checks this.

### 11. What does the stored procedure `get_monthly_sales` do?
It takes a year and returns monthly order count and revenue for that year, excluding cancelled orders. The dashboard fills months with no orders as zero so the chart always shows 12 months.

### 12. What does the trigger `trg_product_stock_update` do?
It is an `AFTER UPDATE` trigger on `products`. When `stock_quantity` changes, it inserts a row into `inventory_log` with old quantity, new quantity and whether it was an increase or decrease.

### 13. Why are indexes created, and name some.
Indexes speed up lookups used by the application: product category/name/active flag, orders by user/status/date, order items by order/product, cart and wishlist by user, and payments by status. For example `idx_orders_date` helps date-range report filters and `idx_products_category` helps category filtering.

### 14. Explain the checkout transaction step by step.
1. Start a transaction.
2. Lock the customer's cart rows joined with products using `SELECT ... FOR UPDATE`.
3. Check every product is active and has enough stock; calculate subtotal, delivery charge (₹49 below ₹500, free above) and total from database prices.
4. Insert the order and order items.
5. Reduce stock with `UPDATE products SET stock_quantity = stock_quantity - %s WHERE product_id = %s AND stock_quantity >= %s`; if no row is updated, raise an error.
6. Insert the payment (Pending for COD, Paid for simulated online payment).
7. Delete the cart rows and commit. Any error rolls everything back.

### 15. How does the transaction prevent overselling and duplicate orders?
Product rows are locked and stock is checked inside the transaction. The guarded `UPDATE ... WHERE stock_quantity >= %s` also fails if stock is insufficient. Cart rows are locked too, so two simultaneous submissions from the same cart cannot both create an order. The test `test_checkout_rolls_back_when_stock_disappears` sets stock to zero after adding to cart and verifies no order is created and the cart is unchanged.

### 16. How does cancellation avoid restoring stock twice?
The order row is read with `FOR UPDATE` inside a transaction and checked to be `Pending` or `Confirmed`. On success the order status becomes `Cancelled`. A second request sees the cancelled status and is refused, so stock is restored exactly once. The automated test posts the cancel request twice and checks the stock value.

### 17. What status transitions are allowed?
Pending → Confirmed or Cancelled; Confirmed → Shipped or Cancelled; Shipped → Delivered; Delivered and Cancelled are final. The route checks this map, and invalid changes are rejected.

### 18. How does payment status change?
- Cash on Delivery: Pending at checkout; becomes Paid when the admin marks the order Delivered.
- Simulated UPI / Card: Paid at checkout.
- Cancelled order (by customer or admin): payment becomes Cancelled.
Paid amount and pending amount are shown separately on the dashboard and payments page so order value and collected cash are not confused.

### 19. Why does the dashboard order value differ from total order amounts?
Order value excludes cancelled orders. Total orders count includes cancelled ones, and the cancelled order value is shown separately in the reconciliation cards.

### 20. How are KPIs calculated?
With explicit SQL, for example:
- Order value: `SUM(total_amount)` where `order_status <> 'Cancelled'`.
- Customers: `COUNT(*)` where `role = 'customer'`.
- Low stock: active products with `stock_quantity <= 5`.
- Collected payments: `SUM(amount)` where `payment_status = 'Paid'`.

### 21. How does CSV export respect the report filters?
The export route reads the same `date_from` and `date_to` parameters, applies `DATE(o.order_date) >= %s` and `<= %s` to the query, and builds the file name from the dates (for example `sales_report_2026-11-01_2026-11-30.csv`). The test compares the exported row count with SQL counts and checks every row date is inside the range.

### 22. How is SQL injection prevented?
All queries use parameterised placeholders (`%s`) with values passed separately to the MySQL connector. No user input is joined into SQL strings. Search, filters, IDs and forms all go through parameters.

### 23. How are CSRF and passwords handled?
Flask-WTF's `CSRFProtect` validates a token on every POST. `app.js` adds a hidden `csrf_token` field to every form using the token in a meta tag. Passwords are hashed with `werkzeug.security.generate_password_hash` (scrypt) and checked with `check_password_hash`. A test disables other protections briefly to confirm that a POST without a token returns HTTP 400.

### 24. What image validation is done for admin uploads?
The extension must be JPG, JPEG, PNG, GIF or WEBP. Pillow opens the file and calls `Image.verify()` to confirm it is a real image. The file is saved with a random UUID name under `static/uploads/`, and the path is stored in `products.image_path`. A rejected file shows an error and does not change the product image.

### 25. How were the tests isolated from live data?
`tests/conftest.py` drops and recreates `shopsphere_test_db` and runs `setup_db.py` with `DB_NAME=shopsphere_test_db`. The Flask app is configured with that database for the test session. `setup_db.py` ignores the hard-coded `USE shopsphere_db` lines in `schema.sql` so it works with any database name. The live `shopsphere_db` is not modified by tests.

### 26. What is the delivery charge rule?
₹49 when the cart subtotal is below ₹500, and free when the subtotal is ₹500 or more. The same rule is used in the cart display, checkout display and checkout transaction.

### 27. Why are product images stored locally?
To avoid broken external links, keep the project self-contained and ensure fast loading. All 36 images are unique 800×800 JPEGs under 70 KB, named by product slug and listed in `docs/IMAGE_CREDITS.md`.

### 28. What would you improve next?
A payment gateway, order status history with timestamps, reviews, coupons, email notifications, paginated admin tables, and automated cross-browser/accessibility tests.
