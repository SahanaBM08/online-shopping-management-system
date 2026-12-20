# Demo Guide — ShopSphere

A suggested script for a 10–15 minute academic demonstration. Practise it once before the viva.

## 1. Before the demo

1. Start MySQL and check the container or service is running.
2. Activate the virtual environment and start the app:

```bash
venv\Scripts\activate
python app.py
```

3. Open <http://127.0.0.1:5000> in a browser.
4. Keep a second browser tab or a private window ready for the admin panel.

Demo accounts:

| Role | Email | Password |
|---|---|---|
| Customer | `customer@shopsphere.com` | `Customer@123` |
| Admin | `admin@shopsphere.com` | `Admin@123` |

## 2. Storefront walkthrough (guest)

1. **Home page** — point out the hero, the six category cards with product counts, Featured products, Latest arrivals, Best sellers and Special offers. Mention that every product has its own local 800×800 photo.
2. **Shop by category** — open any category tile (for example Electronics) and show the filtered catalogue.
3. **Catalogue filters** — search for a product, filter by category and price, sort by price, and show the active filter chips and pagination.
4. **Product detail** — open a product, show the quantity stepper, stock status, delivery rule (₹49 below ₹500, free above), add to cart and wishlist buttons.
5. **Login** — sign in as the demo customer. Show the wishlist and cart counters in the header.
6. **Cart** — change quantity with +/−, show the summary updating, remove one item.
7. **Checkout** — show the numbered steps, the pre-filled default address, and the three payment options. Explain that online payment is simulated.
   - To avoid changing the demo data, you can stop before placing the order, or place one small COD order and cancel it in step 9.
8. **Orders** — open My orders, open an order to show items, totals, delivery address, payment details and the tracking timeline, then open View invoice and use Print / save as PDF.
9. **Cancel an order** — for a Pending or Confirmed order, press Cancel order and confirm in the dialog. Show that the order and payment become Cancelled and that the item goes back to stock.
10. **Profile** — show saved addresses, adding an address, and the password change form with show/hide toggles.

## 3. Admin panel walkthrough

1. Open `/auth/admin/login` (link at the bottom of the customer login page) and sign in with the admin account.
2. **Dashboard** — explain each KPI:
   - Order value (non-cancelled): sum of order totals excluding Cancelled orders.
   - Total orders: all orders including cancelled.
   - Customers, Active products, Pending orders, Low stock items (5 units or fewer).
   - Payment reconciliation: collected (Paid), pending, cancelled orders value and count.
   - Monthly sales chart uses the stored procedure `get_monthly_sales(year)`; orders-by-status chart shows all statuses.
3. **Orders** — filter by status (for example Pending) or date range, open an order, change its status through the allowed transitions, and explain the confirmation dialog. Show that marking a COD order Delivered sets the payment to Paid.
4. **Products** — search and filter, edit a product, and show the image upload field. Mention that uploads are checked with Pillow and saved with a random name.
5. **Categories** — show the inline edit form; point out that the Delete button is disabled for categories that contain products (and the server also blocks it).
6. **Inventory** — show low-stock and out-of-stock counts and update a stock value; mention the trigger that logs stock changes to `inventory_log`.
7. **Payments** — show collected, pending and cancelled totals and the status filter.
8. **Sales reports** — set a date range (for example the sample data month) and apply filters; show that summary cards, daily sales, category sales, top products, status distribution and customer summary update. Click Export CSV and show that the downloaded file name contains the date range. Point out that the monthly table is labelled as the full calendar year.
9. **Customers** — open a customer to show their order history.

## 4. Database talking points

- Show the schema in `database/schema.sql` or in MySQL Workbench / `SHOW TABLES`.
- Highlight: primary and foreign keys, CHECK constraints (non-negative prices, stock and quantity > 0), unique constraints on email and on cart/wishlist (user, product).
- Explain the two views (`customer_order_summary`, `product_sales_summary`), the stored procedure and the trigger.
- Explain the checkout transaction: cart and product rows are locked with `FOR UPDATE`, prices come from the database, stock is reduced with a conditional update, and the whole operation rolls back if any check fails.
- Explain why `order_items.unit_price` stores the price at the time of purchase, so later price changes do not change old orders.

## 5. Useful commands

```bash
# Run automated tests (isolated test database, does not touch live data)
venv\Scripts\python -m pytest tests/test_app.py -q

# Start the app
venv\Scripts\python app.py

# Check the product image folder (should list 36 jpg files)
dir static\images\products
```

## 6. Likely viva questions

See `docs/VIVA_QUESTIONS.md` for 25 questions with short answers covering schema, normalisation, transactions, indexes, views, procedure, trigger, security and testing.
