# Test Report — ShopSphere 2.0

Date of last run: 20 December 2026

## Environment

- Windows 11 (Git Bash shell), Python 3.13 in a local `venv`
- Flask 3.1.2, Flask-WTF 1.2.2, mysql-connector-python 9.5.0, Pillow 11.0.0, pytest, Playwright 1.66.1, pytest-playwright 0.10.0
- MySQL 8.0 in Docker container `shopsphere-mysql` on 127.0.0.1:3306
- Flask test client for automated tests
- Packaged Chromium browser (Freebuff Local browser) for visual checks against the running dev server at `http://127.0.0.1:5000`

## Automated tests

Command:

```bash
venv\Scripts\python -m pytest tests/test_app.py -q
```

Observed result:

```
.............................                                            [100%]
29 passed in 12.83s
```

Browser end-to-end tests (Playwright, Chromium, live Flask server):

```bash
venv\Scripts\python -m pytest tests/test_e2e.py -q
```

Observed result:

```
..                                                                       [100%]
2 passed in 14.19s
```

Run both suites together:

```bash
venv\Scripts\python -m pytest tests/test_app.py tests/test_e2e.py -q
```

Observed result: 31 passed.

### Test isolation

- `tests/conftest.py` drops and recreates the database `shopsphere_test_db` at the start of each test session (`DROP DATABASE IF EXISTS`), then runs `setup_db.py` with `DB_NAME=shopsphere_test_db`.
- The Flask app config uses `DB_NAME=shopsphere_test_db` for the whole test session.
- The live database `shopsphere_db` is not written to by the automated tests. Its records (products, orders, stock, payments) were inspected before and after the run and did not change.
- CSRF is disabled for the test client by configuration; one dedicated test turns CSRF on again and checks that a POST without a token is rejected with HTTP 400.

### Tests and what they check (all passed)

| # | Test | Checks |
|---:|---|---|
| 1 | `test_home_page_renders_storefront` | Home page renders all sections, uses the ₹ currency format and has no old `cat1.jpg` references |
| 2 | `test_products_catalogue_search_and_filters` | Product count matches SQL, search, category filter, price range, out-of-stock filter and empty state |
| 3 | `test_product_detail_and_missing_product` | Product detail renders with local image and add-to-cart; unknown product redirects |
| 4 | `test_all_36_product_images_are_unique_local_and_optimised` | 36 unique local image paths, all files exist, all 800×800 and under 150 KB |
| 5 | `test_register_and_duplicate_email` | Registration creates a customer; duplicate email is rejected |
| 6 | `test_registration_validation_errors` | Empty name, invalid email, short password, mismatch and bad phone are reported |
| 7 | `test_login_is_role_separated` | Customers cannot use the admin login, admins are redirected to the admin login, wrong password rejected |
| 8 | `test_admin_access_requires_admin_role` | Guests and customers are blocked from the admin dashboard; admin gets 200 |
| 9 | `test_csrf_protection_rejects_post_without_token` | POST without a CSRF token returns 400 when CSRF is enabled |
| 10 | `test_profile_update_and_password_change` | Name/phone update, wrong current password rejected, password change stored as a new hash and usable for login |
| 11 | `test_cart_add_update_remove_and_stock_cap` | Add to cart, delta +1 / −1, quantity capped at available stock, remove |
| 12 | `test_open_redirect_is_blocked` | `next=https://evil.example.com/...` is ignored and redirect stays local |
| 13 | `test_wishlist_toggle_and_move_to_cart` | Add to wishlist, move to cart removes from wishlist and adds to cart |
| 14 | `test_checkout_online_payment_creates_order_and_reduces_stock` | Order totals, paid simulated payment, stock reduced, cart cleared, confirmation renders |
| 15 | `test_checkout_cod_sets_pending_payment_and_delivery_charge` | ₹49 delivery below ₹500, COD payment stays Pending |
| 16 | `test_checkout_rolls_back_when_stock_disappears` | If stock vanishes before checkout, order is not created, stock is not negative and cart stays intact |
| 17 | `test_customer_cancel_restores_stock_once` | Cancel sets order and payment to Cancelled, restores stock once; a second cancel does not restore again |
| 18 | `test_customer_cannot_cancel_shipped_order_or_see_other_orders` | Shipped order cannot be cancelled; another customer's order and invoice are hidden |
| 19 | `test_customer_orders_page_and_order_detail` | Orders list, order detail timeline and invoice page render |
| 20 | `test_admin_status_transitions_cod_paid_and_invalid_moves` | Allowed transitions work, invalid moves are rejected, COD becomes Paid on Delivered |
| 21 | `test_admin_cancel_restores_stock` | Admin cancellation restores stock once and sets payment Cancelled; repeat is rejected |
| 22 | `test_admin_dashboard_kpis_use_explicit_sql` | KPI and reconciliation values match SQL sums; all 12 month names are present |
| 23 | `test_product_sales_summary_view_excludes_cancelled_orders` | Cancelled order item is not counted by the view |
| 24 | `test_admin_product_create_edit_and_image_validation` | Product add, fake image rejected, real PNG accepted with UUID file name, edit saved, test data cleaned up |
| 25 | `test_admin_category_crud_and_delete_protection` | Category add/edit/delete; category with products cannot be deleted |
| 26 | `test_admin_inventory_update_and_validation` | Stock update works; negative stock rejected and value unchanged |
| 27 | `test_admin_pages_render` | All main admin pages and the filtered reports page return 200 |
| 28 | `test_reports_and_csv_export_respect_date_filters` | CSV rows fall inside the chosen dates, counts match SQL, file name includes the range, no-filter export has all orders |
| 29 | `test_admin_payments_and_orders_pages_show_payment_info` | Admin orders and payments pages show payment method/status and collected total |

## Manual browser verification

The running application (`python app.py`, `http://127.0.0.1:5000`) was opened in the packaged Chromium browser. Screen sizes were set with the browser viewport tool.

### Checked visually (screenshots reviewed)

| Page | Widths | Result |
|---|---|---|
| Home (guest) | 1440×950, 390×844 | Header, hero, product photography, buttons and trust row render correctly; no page-level horizontal scrolling |
| Customer login | 1440×950 | Two-panel layout renders; password show/hide button present |
| Admin login | 1440×950 | Admin side panel and form render and submit correctly (Enter key used to submit) |
| Product detail (customer) | 1440×950 | Two-column layout, local image loaded (800 px source), price, stock, stepper, add to cart, buy now and wishlist controls visible |
| Shopping cart (customer) | 1440×950 | Two line items with images, steppers, remove buttons and order summary |
| Checkout (customer) | 1440×950 | Numbered steps, delivery form pre-filled from the default address, payment cards, order summary and place-order button |
| My orders (customer) | 1440×950 | Order cards with thumbnails, status and payment pills, totals and actions |
| Order detail (customer) | 1440×950 | Items table, totals, delivery address, payment details and 4-step timeline (3 done for a Delivered order) |
| Profile (customer) | 1440×950 | Personal info, password panel, default address card and add-address form |
| Admin dashboard | 1440×950 | Six KPI cards, reconciliation cards, bar chart and doughnut chart drawn |
| Admin dashboard | 390×844 | Sidebar hidden off-canvas; menu button opens the sidebar; cards stack in one column; page does not scroll horizontally; recent orders table scrolls inside its card |
| Sales reports (date filtered) | 1440×950 | Filter chip, summary cards, daily and monthly sales tables render |

### DOM measurements taken

- **1440:** home page `scrollWidth` 1425 px, viewport 1440 px; no overflowing elements.
- **1280:** products page body width 1265 px, 4 product cards per row, no horizontal page scroll.
- **768:** products page body width 753 px, filters stack above products, no horizontal page scroll.
- **390:** home page body width 375 px, hero collapses to one column, header wraps brand/actions and search, category nav scrolls inside its own row.
- **390 (admin):** `margin-left` of main content is 0, menu button is shown, sidebar `translateX(-100%)` when closed and `none` when opened; Escape closes it. The recent orders table is wider than its card and scrolls inside `.table-wrap` (`scrollLeft` reached 150 px), while `window.scrollX` stays 0.

### Values confirmed on the live dashboard (1440)

Order value ₹34,334 · Total orders 10 · Customers 5 · Active products 36 · Pending orders 2 · Low stock items 5 · Collected payments ₹33,038 · Pending payments ₹1,296 · Cancelled orders ₹1,048 (1 order).

On the reports page with `date_from=2026-11-01&date_to=2026-11-30`: order value ₹34,334, non-cancelled orders 9 (the cancelled order is in November and is excluded), collected payments ₹33,038, pending payments ₹1,296; the export link carried the same date parameters.

### Console and network

- No console errors were recorded on the storefront pages, product detail, cart, checkout, orders, profile, admin dashboard or sales reports.
- One informational browser message appeared on the admin login page: "Autofocus processing was blocked because a document already has a focused element." It is not an application error.
- All stylesheets, scripts, fonts and product images returned HTTP 200 in the captured network log. No `cat1.jpg`–`cat6.jpg` requests occurred.

## What was not verified

- Firefox, Safari, Edge and physical mobile devices were not tested; all browser checks used the packaged Chromium browser.
- No automated accessibility audit (for example axe or Lighthouse) was run. Labels, focus styles, skip link and colour contrast were reviewed by code inspection and visual checks only.
- CSS hover and transition effects were not watched in motion because the browser tool pauses animations while idle.
- Checkout and admin status changes are now also exercised through the browser UI by the Playwright E2E suite (2 tests). Other write flows (cancellation, product/category/inventory updates, image uploads) remain test-client only. During the browser walkthrough, one test item added to the live cart was removed again with SQL, and the pre-existing cart row (cart_id 5) was left unchanged.
- The CSV file download was verified with the test client (content and file name), not by clicking the download button in the browser.
- Load, performance and concurrent multi-user stress testing were not performed. Concurrency safety was reviewed by code and tested with sequential repeated requests.
