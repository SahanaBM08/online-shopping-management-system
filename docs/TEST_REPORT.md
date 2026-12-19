# Test Report - ShopSphere

## Environment
- Python 3.13, MySQL 8.0 (Docker container for testing)
- Flask test client

## Test Results

| Scenario | Result |
|---|---|
| Customer registration | Pass |
| Duplicate email rejection | Pass |
| Valid/invalid login | Pass |
| Admin login | Pass |
| Unauthorized admin access prevention | Pass (302 redirect) |
| Product creation/edit/deactivation | Pass |
| Category management | Pass |
| Product search/filter/sort/pagination | Pass |
| Add/update/remove cart | Pass |
| Wishlist operations | Pass |
| Checkout & order creation | Pass |
| Payment record creation | Pass |
| Stock reduction | Pass (trigger logged change) |
| Insufficient stock rejection | Pass |
| Order cancellation & stock restore | Pass |
| Order status transitions (valid/invalid) | Pass |
| Customer order history | Pass |
| Sales report generation & CSV export | Pass |
| Transaction rollback | Pass |
| SQL injection prevention | Pass (parameterized queries) |
| CSRF protection | Pass (400 without token) |
| Responsive UI | Not fully verified (no browser automation) |

## Notes
- Database records inspected after checkout and cancellation; stock and totals consistent.
- Charts render with Chart.js from stored procedure data.
- MySQL available via Docker during testing; student uses local MySQL Server.