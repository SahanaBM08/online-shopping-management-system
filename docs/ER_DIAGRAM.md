# ER Diagram - ShopSphere

## Entity Relationship Diagram (Mermaid)

```mermaid
erDiagram
    USERS ||--o{ ADDRESSES : has
    USERS ||--o{ CART : has
    USERS ||--o{ WISHLIST : has
    USERS ||--o{ ORDERS : places
    CATEGORIES ||--o{ PRODUCTS : contains
    PRODUCTS ||--o{ CART : in
    PRODUCTS ||--o{ WISHLIST : in
    PRODUCTS ||--o{ ORDER_ITEMS : in
    PRODUCTS ||--o{ INVENTORY_LOG : logs
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--|| PAYMENTS : has

    USERS {
        int user_id PK
        string full_name
        string email
        string phone
        string password_hash
        enum role
        datetime created_at
    }
    CATEGORIES {
        int category_id PK
        string category_name
        text description
        datetime created_at
    }
    PRODUCTS {
        int product_id PK
        int category_id FK
        string product_name
        text description
        decimal original_price
        decimal selling_price
        int stock_quantity
        string image_path
        boolean is_featured
        boolean is_active
        datetime created_at
    }
    ADDRESSES {
        int address_id PK
        int user_id FK
        string address_line
        string city
        string state
        string pin_code
        string phone
        boolean is_default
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
        enum order_status
        text delivery_address
        string delivery_phone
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
        int order_id FK
        string payment_method
        decimal amount
        string payment_status
        datetime payment_date
    }
    INVENTORY_LOG {
        int log_id PK
        int product_id FK
        int old_quantity
        int new_quantity
        string change_type
        datetime changed_at
    }
```

## Order Placement Flowchart

```mermaid
flowchart TD
    A[Customer clicks Place Order] --> B{Session valid?}
    B -- No --> C[Redirect to login]
    B -- Yes --> D[Validate cart not empty]
    D --> E[Check stock for each item]
    E -- Insufficient --> F[Show error, rollback]
    E -- OK --> G[Recompute total from DB prices]
    G --> H[Create order record]
    H --> I[Create order_items]
    I --> J[Reduce product stock]
    J --> K[Create payment record]
    K --> L[Clear cart]
    L --> M[Commit transaction]
    M --> N[Show confirmation]
    F --> O[Rollback]
```