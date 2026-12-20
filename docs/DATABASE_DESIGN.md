# Database Design — ShopSphere

## 1. Overview

- **DBMS:** MySQL 8.0, InnoDB storage engine (transactions, row-level locking and foreign keys).
- **Database name:** `shopsphere_db` (configurable with `DB_NAME`; tests use `shopsphere_test_db`).
- **Character set:** `utf8mb4` / `utf8mb4_unicode_ci`.
- **Definition files:** `database/schema.sql` (structure) and `database/seed.sql` (sample data). `setup_db.py` applies the schema and seeds data only when the database has no users.

## 2. Tables

| Table | Purpose | Important columns and rules |
|---|---|---|
| `users` | Customers and administrators | `user_id` PK; `email` UNIQUE; `password_hash` stores a Werkzeug scrypt hash; `role` ENUM('customer','admin') |
| `addresses` | Saved delivery addresses | `user_id` FK → `users` (CASCADE); `is_default` flag; `pin_code`, `phone` |
| `categories` | Product categories | `category_name` UNIQUE; deleting a category that still has products is blocked by the FK (`ON DELETE RESTRICT`) and by the route check |
| `products` | Catalogue | `category_id` FK → `categories` (RESTRICT); prices and stock have CHECK ≥ 0; `image_path`; `is_featured`; `is_active` |
| `cart` | Per-user shopping cart | UNIQUE(`user_id`, `product_id`); `quantity` CHECK > 0; FKs CASCADE |
| `wishlist` | Per-user saved products | UNIQUE(`user_id`, `product_id`); FKs CASCADE |
| `orders` | Placed orders | `user_id` FK → `users` (RESTRICT so history remains); `subtotal`, `delivery_charge`, `total_amount` CHECK ≥ 0; `order_status` ENUM; delivery address and phone copied into the order so later edits to saved addresses do not change past orders |
| `order_items` | Line items of an order | `order_id` FK → `orders` (CASCADE); `product_id` FK → `products` (RESTRICT); `quantity` CHECK > 0; `unit_price` keeps the price at the time of purchase |
| `payments` | One payment per order | `order_id` UNIQUE FK → `orders` (CASCADE); `payment_method`; `amount` CHECK ≥ 0; `payment_status` (Pending, Paid, Cancelled); `payment_date` |
| `inventory_log` | Audit trail of stock changes | Written by the trigger `trg_product_stock_update` with old quantity, new quantity and change type (increase / decrease) |

### Indexes

```sql
CREATE INDEX idx_products_category ON products(category_id);
CREATE INDEX idx_products_name ON products(product_name);
CREATE INDEX idx_products_active ON products(is_active);
CREATE INDEX idx_orders_user ON orders(user_id);
CREATE INDEX idx_orders_status ON orders(order_status);
CREATE INDEX idx_orders_date ON orders(order_date);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_order_items_product ON order_items(product_id);
CREATE INDEX idx_cart_user ON cart(user_id);
CREATE INDEX idx_wishlist_user ON wishlist(user_id);
CREATE INDEX idx_addresses_user ON addresses(user_id);
CREATE INDEX idx_payments_status ON payments(payment_status);
```

These cover the frequent lookups: catalogue filtering by category/name/active flag, order lookups by customer, status and date, order-item joins, cart/wishlist/address lookups by user, and payment filtering by status.

### Normalisation

The schema is in third normal form (3NF):

- Each table stores facts about one entity; every non-key column depends on the whole primary key (all keys are single-column surrogates).
- Repeated groups are moved to separate tables: order lines (`order_items`), multiple addresses (`addresses`), cart lines (`cart`), wishlist lines (`wishlist`).
- Derived values such as the order subtotal/total and line totals are stored only where they are needed for historical accuracy (order totals are snapshots at purchase time). Cart line subtotals are calculated in SQL (`quantity * selling_price`), not stored.
- Category name is stored only in `categories` and referenced through `category_id`.
- Product name, price and image are denormalised into `order_items`/`orders` only as intentional historical snapshots (`unit_price`, delivery address).

## 3. Views

### `customer_order_summary`

```sql
CREATE OR REPLACE VIEW customer_order_summary AS
SELECT u.user_id, u.full_name, u.email,
       COUNT(o.order_id) AS total_orders,
       COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN o.total_amount ELSE 0 END), 0) AS total_spent,
       MAX(o.order_date) AS last_order_date
FROM users u
LEFT JOIN orders o ON u.user_id = o.user_id
WHERE u.role = 'customer'
GROUP BY u.user_id, u.full_name, u.email;
```

### `product_sales_summary`

```sql
CREATE OR REPLACE VIEW product_sales_summary AS
SELECT p.product_id, p.product_name, c.category_name, p.selling_price, p.stock_quantity,
       COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity ELSE 0 END), 0) AS total_sold,
       COALESCE(SUM(CASE WHEN o.order_status <> 'Cancelled' THEN oi.quantity * oi.unit_price ELSE 0 END), 0) AS total_revenue
FROM products p
LEFT JOIN categories c ON p.category_id = c.category_id
LEFT JOIN order_items oi ON p.product_id = oi.product_id
LEFT JOIN orders o ON oi.order_id = o.order_id
GROUP BY p.product_id, p.product_name, c.category_name, p.selling_price, p.stock_quantity;
```

> **Fix in ShopSphere 2.0:** the earlier version of `product_sales_summary` counted items from cancelled orders. Both views now use `CASE WHEN o.order_status <> 'Cancelled'` so cancelled orders do not inflate units sold or revenue. The live database view was replaced and `schema.sql` was updated.

## 4. Stored procedure

`get_monthly_sales(p_year)` returns one row per month that has orders in the given year:

```sql
CREATE PROCEDURE get_monthly_sales(IN p_year INT)
BEGIN
    SELECT MONTH(order_date) AS month_number,
           DATE_FORMAT(order_date, '%M') AS month_name,
           COUNT(order_id) AS total_orders,
           COALESCE(SUM(total_amount), 0) AS total_revenue
    FROM orders
    WHERE YEAR(order_date) = p_year AND order_status <> 'Cancelled'
    GROUP BY MONTH(order_date), DATE_FORMAT(order_date, '%M')
    ORDER BY MONTH(order_date);
END
```

The admin dashboard and reports call this procedure and fill missing months with zeros in Python, so the 12-month chart always shows January to December.

## 5. Trigger

`trg_product_stock_update` runs after every update on `products`. When `stock_quantity` changes, it inserts a row into `inventory_log` with the old value, new value and change type (`increase` or `decrease`). This gives an audit trail for checkout stock reductions, cancellations, inventory updates and seeded adjustments.

## 6. Transaction and concurrency design

### Checkout (`POST /checkout`)

1. `START TRANSACTION` (after rolling back any implicit transaction on the pooled connection).
2. Lock the customer's cart rows joined with their products using `SELECT ... FOR UPDATE`:
   ```sql
   SELECT c.cart_id, c.quantity, p.product_id, p.product_name, p.selling_price,
          p.stock_quantity, p.is_active
   FROM cart c JOIN products p ON c.product_id = p.product_id
   WHERE c.user_id = %s FOR UPDATE
   ```
3. Re-validate every item: product active, stock ≥ quantity; calculate subtotal from database prices, delivery charge (₹49 if subtotal < ₹500, else 0) and total.
4. Insert the order, insert each order item with the current selling price as `unit_price`, and reduce stock with a guarded update:
   ```sql
   UPDATE products SET stock_quantity = stock_quantity - %s
   WHERE product_id = %s AND stock_quantity >= %s
   ```
   If the affected row count is not 1, raise and roll back.
5. Insert the payment: `Pending` for Cash on Delivery, `Paid` for simulated UPI/card.
6. Delete the user's cart rows (and optionally save the address).
7. `COMMIT`. Any error rolls back the whole transaction, so no partial order, payment or stock change remains.

The lock on the cart rows also prevents two simultaneous submissions from creating duplicate orders from the same cart.

### Customer cancellation (`POST /order/cancel`)

`SELECT * FROM orders WHERE order_id = %s AND user_id = %s FOR UPDATE` locks the order. The route checks the order belongs to the customer and is in `Pending` or `Confirmed`, adds each line's quantity back to product stock, sets the order to `Cancelled` and the payment to `Cancelled`, then commits. Because the row is locked and re-read inside the transaction, a repeated or concurrent cancellation cannot restore stock a second time.

### Admin status change (`POST /admin/order/update-status`)

The order row is locked with `FOR UPDATE`. The route checks the requested status against the transition table:

```
Pending   -> Confirmed | Cancelled
Confirmed -> Shipped   | Cancelled
Shipped   -> Delivered
Delivered -> (final)
Cancelled -> (final)
```

- Moving to `Cancelled` restores stock and sets the payment to `Cancelled`.
- Moving to `Delivered` changes a `Pending` payment (Cash on Delivery) to `Paid`.
- Everything happens in one transaction with rollback on failure.

## 7. Reporting SQL (explicit definitions)

| Metric | Definition |
|---|---|
| Order value (non-cancelled) | `SUM(total_amount)` of orders where `order_status <> 'Cancelled'` |
| Total orders | `COUNT(*)` of all orders |
| Customers | `COUNT(*)` of users with `role = 'customer'` |
| Active products | `COUNT(*)` of products with `is_active = 1` |
| Pending orders | `COUNT(*)` of orders with `order_status = 'Pending'` |
| Low stock items | Active products with `stock_quantity <= 5` |
| Collected payments | `SUM(amount)` of payments with `payment_status = 'Paid'` |
| Pending payments | `SUM(amount)` of payments with `payment_status = 'Pending'` |
| Cancelled orders | `SUM(total_amount)` and count of orders with `order_status = 'Cancelled'` |

Reports add date filters with `DATE(o.order_date) >= %s` and `DATE(o.order_date) <= %s` on the non-cancelled revenue queries, and the CSV export applies the same date filters to the exported orders.

## 8. Data protection and integrity notes

- All SQL uses parameterised queries (`%s` placeholders); no user input is concatenated into SQL.
- Product images uploaded by the admin are validated with Pillow (`Image.verify()`) and saved under a UUID file name; the stored path is always `/static/uploads/prod_<uuid>.<ext>`.
- Prices, stock and totals are checked both in the routes and by database CHECK constraints.
- Seed data was preserved: product IDs, prices, existing order/payment relationships and stock values in the live database were not modified when the product descriptions and image paths were updated.
