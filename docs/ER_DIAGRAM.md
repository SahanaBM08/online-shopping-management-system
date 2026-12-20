# ER Diagram — ShopSphere

The database uses ten InnoDB tables. `users` holds both customers and administrators (distinguished by `role`). The diagram below is written in Mermaid and renders on GitHub, VS Code (Mermaid preview) and mermaid.live.

```mermaid
erDiagram
    USERS ||--o{ ADDRESSES : "saves"
    USERS ||--o{ CART : "has"
    USERS ||--o{ WISHLIST : "saves"
    USERS ||--o{ ORDERS : "places"

    CATEGORIES ||--o{ PRODUCTS : "contains"

    PRODUCTS ||--o{ CART : "added to"
    PRODUCTS ||--o{ WISHLIST : "saved in"
    PRODUCTS ||--o{ ORDER_ITEMS : "ordered as"
    PRODUCTS ||--o{ INVENTORY_LOG : "stock audited in"

    ORDERS ||--|{ ORDER_ITEMS : "contains"
    ORDERS ||--|| PAYMENTS : "paid by"

    USERS {
        int user_id PK
        varchar full_name
        varchar email UK
        varchar phone
        varchar password_hash
        enum role "customer | admin"
        datetime created_at
    }
    ADDRESSES {
        int address_id PK
        int user_id FK
        varchar address_line
        varchar city
        varchar state
        varchar pin_code
        varchar phone
        boolean is_default
    }
    CATEGORIES {
        int category_id PK
        varchar category_name UK
        text description
        datetime created_at
    }
    PRODUCTS {
        int product_id PK
        int category_id FK
        varchar product_name
        text description
        decimal original_price
        decimal selling_price
        int stock_quantity
        varchar image_path
        boolean is_featured
        boolean is_active
        datetime created_at
    }
    CART {
        int cart_id PK
        int user_id FK
        int product_id FK
        int quantity
        datetime added_at
    }
    WISHLIST {
        int wishlist_id PK
        int user_id FK
        int product_id FK
        datetime added_at
    }
    ORDERS {
        int order_id PK
        int user_id FK
        datetime order_date
        decimal subtotal
        decimal delivery_charge
        decimal total_amount
        enum order_status "Pending | Confirmed | Shipped | Delivered | Cancelled"
        text delivery_address
        varchar delivery_phone
    }
    ORDER_ITEMS {
        int order_item_id PK
        int order_id FK
        int product_id FK
        int quantity
        decimal unit_price
    }
    PAYMENTS {
        int payment_id PK
        int order_id FK,UK
        varchar payment_method
        decimal amount
        varchar payment_status "Pending | Paid | Cancelled"
        datetime payment_date
    }
    INVENTORY_LOG {
        int log_id PK
        int product_id FK
        int old_quantity
        int new_quantity
        varchar change_type "increase | decrease"
        datetime changed_at
    }
```

## Relationships in words

| Relationship | Type | Foreign key and rule |
|---|---|---|
| User → Addresses | One-to-many | `addresses.user_id` → `users.user_id`, `ON DELETE CASCADE` |
| User → Cart | One-to-many | `cart.user_id` → `users.user_id`, `ON DELETE CASCADE`; unique (`user_id`, `product_id`) |
| User → Wishlist | One-to-many | `wishlist.user_id` → `users.user_id`, `ON DELETE CASCADE`; unique (`user_id`, `product_id`) |
| User → Orders | One-to-many | `orders.user_id` → `users.user_id`, `ON DELETE RESTRICT` (order history is kept) |
| Category → Products | One-to-many | `products.category_id` → `categories.category_id`, `ON DELETE RESTRICT` (a category with products cannot be deleted) |
| Product → Cart / Wishlist | One-to-many | `product_id` → `products.product_id`, `ON DELETE CASCADE` |
| Product → Order items | One-to-many | `order_items.product_id` → `products.product_id`, `ON DELETE RESTRICT`; `unit_price` stores the purchase-time price |
| Order → Order items | One-to-many | `order_items.order_id` → `orders.order_id`, `ON DELETE CASCADE` |
| Order → Payment | One-to-one | `payments.order_id` is `UNIQUE` and references `orders.order_id`; `ON DELETE CASCADE` |
| Product → Inventory log | One-to-many | `inventory_log.product_id` → `products.product_id`, `ON DELETE CASCADE`; rows are written by the trigger `trg_product_stock_update` |

## Key constraints and indexes

- **Primary keys:** every table has a surrogate `INT AUTO_INCREMENT` primary key.
- **Unique keys:** `users.email`, `categories.category_name`, `cart (user_id, product_id)`, `wishlist (user_id, product_id)`, `payments.order_id`.
- **CHECK constraints:** non-negative `original_price`, `selling_price`, `stock_quantity`, `subtotal`, `delivery_charge`, `total_amount`, `unit_price`, `amount`; `quantity > 0` in `cart` and `order_items`.
- **Indexes:** `products(category_id)`, `products(product_name)`, `products(is_active)`, `orders(user_id)`, `orders(order_status)`, `orders(order_date)`, `order_items(order_id)`, `order_items(product_id)`, `cart(user_id)`, `wishlist(user_id)`, `addresses(user_id)`, `payments(payment_status)`.

A full description of the views, stored procedure, trigger and transaction flows is in `docs/DATABASE_DESIGN.md`.
