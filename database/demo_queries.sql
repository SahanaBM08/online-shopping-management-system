-- ============================================================
-- ShopSphere - Demonstration Queries
-- Run these in MySQL to demonstrate DBMS concepts during viva.
-- ============================================================

USE shopsphere_db;

-- 1. INSERT: add a new customer (example)
-- INSERT INTO users (full_name, email, phone, password_hash, role)
-- VALUES ('Demo User', 'demo@shopsphere.com', '9999999999', 'hash', 'customer');

-- 2. SELECT with WHERE and ORDER BY: list active products sorted by price
SELECT product_id, product_name, selling_price, stock_quantity
FROM products
WHERE is_active = 1
ORDER BY selling_price ASC;

-- 3. INNER JOIN: products with category names
SELECT p.product_id, p.product_name, c.category_name, p.selling_price
FROM products p
INNER JOIN categories c ON p.category_id = c.category_id;

-- 4. LEFT JOIN: all categories with product count (including empty)
SELECT c.category_name, COUNT(p.product_id) AS product_count
FROM categories c
LEFT JOIN products p ON c.category_id = p.category_id
GROUP BY c.category_id;

-- 5. Aggregate: total revenue (excluding cancelled)
SELECT COALESCE(SUM(total_amount), 0) AS total_revenue
FROM orders
WHERE order_status <> 'Cancelled';

-- 6. GROUP BY + HAVING: categories with more than 5 products
SELECT c.category_name, COUNT(p.product_id) AS cnt
FROM categories c JOIN products p ON c.category_id = p.category_id
GROUP BY c.category_id
HAVING COUNT(p.product_id) > 5;

-- 7. Subquery: products priced above average
SELECT product_name, selling_price
FROM products
WHERE selling_price > (SELECT AVG(selling_price) FROM products);

-- 8. View: customer order summary
SELECT * FROM customer_order_summary ORDER BY total_spent DESC;

-- 9. View: product sales summary
SELECT * FROM product_sales_summary ORDER BY total_sold DESC LIMIT 10;

-- 10. Stored procedure: monthly sales for 2026
CALL get_monthly_sales(2026);

-- 11. Transaction example (manual)
-- START TRANSACTION;
-- UPDATE products SET stock_quantity = stock_quantity - 1 WHERE product_id = 1;
-- INSERT INTO orders (...) VALUES (...);
-- COMMIT;  -- or ROLLBACK;

-- 12. Trigger check: inventory log
SELECT * FROM inventory_log ORDER BY log_id DESC LIMIT 10;