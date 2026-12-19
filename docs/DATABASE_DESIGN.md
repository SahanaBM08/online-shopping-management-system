# Database Design - ShopSphere

## Database Name
`shopsphere_db` (MySQL 8.0, InnoDB, utf8mb4)

## Tables

### users
- user_id (PK, AI)
- full_name, email (UNIQUE), phone
- password_hash, role (ENUM customer/admin)
- created_at

### categories
- category_id (PK, AI), category_name (UNIQUE), description, created_at

### products
- product_id (PK, AI), category_id (FK -> categories)
- product_name, description
- original_price, selling_price (CHECK >= 0)
- stock_quantity (CHECK >= 0)
- image_path, is_featured, is_active, created_at

### addresses
- address_id (PK, AI), user_id (FK -> users)
- address_line, city, state, pin_code, phone, is_default

### cart
- cart_id (PK, AI), user_id (FK), product_id (FK)
- quantity (CHECK > 0), added_at
- UNIQUE(user_id, product_id)

### wishlist
- wishlist_id (PK, AI), user_id (FK), product_id (FK)
- added_at
- UNIQUE(user_id, product_id)

### orders
- order_id (PK, AI), user_id (FK)
- order_date, subtotal, delivery_charge, total_amount (CHECK >= 0)
- order_status (ENUM Pending/Confirmed/Shipped/Delivered/Cancelled)
- delivery_address (snapshot), delivery_phone

### order_items
- order_item_id (PK, AI), order_id (FK), product_id (FK)
- quantity (CHECK > 0), unit_price (purchase-time snapshot)

### payments
- payment_id (PK, AI), order_id (FK, UNIQUE)
- payment_method, amount, payment_status, payment_date

### inventory_log
- log_id (PK, AI), product_id (FK)
- old_quantity, new_quantity, change_type, changed_at

## Relationships
- users 1..* addresses, cart, wishlist, orders
- categories 1..* products
- orders 1..* order_items
- orders 1..1 payments
- products 1..* order_items, cart, wishlist, inventory_log

## Normalization
All tables are in 3NF: atomic values, no partial or transitive dependencies, foreign keys reference PKs.

## Views
- `customer_order_summary`: per-customer order count, total spent, last order date.
- `product_sales_summary`: per-product units sold and revenue.

## Stored Procedure
- `get_monthly_sales(p_year)`: monthly revenue and order count for a year.

## Trigger
- `trg_product_stock_update`: AFTER UPDATE on products; logs stock changes into inventory_log (auditing only, no duplicate deduction).

## Indexes
On foreign keys and frequently searched columns: products(category_id, product_name, is_active), orders(user_id, order_status, order_date), order_items(order_id, product_id), cart(user_id), wishlist(user_id), addresses(user_id), payments(payment_status).

## Transactions
- Order placement: validates stock, creates order/items/payment, reduces stock, clears cart. Rollback on any failure.
- Order cancellation: restores stock, updates order and payment status. Rollback on failure.