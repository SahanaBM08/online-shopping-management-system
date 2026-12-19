# Viva Questions - ShopSphere

1. **What is ShopSphere?**
   An online shopping management system with customer and admin modules, backed by MySQL.

2. **Which technologies are used?**
   HTML, CSS, JavaScript, Bootstrap, Python Flask, MySQL, Jinja2, Werkzeug.

3. **What is a primary key?**
   A column (or set) that uniquely identifies each row in a table. Example: user_id in users.

4. **What is a foreign key?**
   A column that references the primary key of another table, enforcing referential integrity. Example: category_id in products.

5. **What is referential integrity?**
   Ensuring relationships between tables remain valid; you cannot have an order for a non-existent user.

6. **What is 3NF?**
   Third Normal Form: a table is in 1NF (atomic values), 2NF (no partial dependency), 3NF (no transitive dependency).

7. **What is normalization?**
   Organizing data to reduce redundancy and improve integrity.

8. **What is a JOIN?**
   Combining rows from two or more tables based on a related column.

9. **Difference between INNER and LEFT JOIN?**
   INNER JOIN returns only matching rows; LEFT JOIN returns all left rows plus matching right rows (NULL if none).

10. **What is GROUP BY?**
    Groups rows sharing a value so aggregate functions can be applied per group.

11. **What is HAVING?**
    Filters groups after GROUP BY, unlike WHERE which filters rows before grouping.

12. **What are aggregate functions?**
    Functions like COUNT, SUM, AVG, MAX, MIN that compute a single value from many rows.

13. **What is a subquery?**
    A query nested inside another query, used for filtering or computation.

14. **What is a view?**
    A virtual table defined by a stored SELECT query. ShopSphere has customer_order_summary and product_sales_summary.

15. **What is a stored procedure?**
    A saved SQL routine. ShopSphere uses get_monthly_sales(year) for monthly reports.

16. **What is a trigger?**
    Code that runs automatically on INSERT/UPDATE/DELETE. ShopSphere logs stock changes to inventory_log.

17. **What is an index?**
    A data structure that speeds up searches on a column. Added on FKs and searched columns.

18. **What is a transaction?**
    A group of SQL statements that succeed or fail together (ACID).

19. **What are ACID properties?**
    Atomicity, Consistency, Isolation, Durability.

20. **How is order placement transactional?**
    It validates stock, creates order/items/payment, reduces stock and clears cart inside one transaction; rollback on failure.

21. **How is cancellation transactional?**
    It restores stock and updates order/payment status in one transaction.

22. **How are passwords stored?**
    As Werkzeug password hashes (scrypt), never plaintext.

23. **How is authentication done?**
    Flask Sessions store user_id and role after login.

24. **How is authorization enforced?**
    admin_required decorator checks session role before allowing admin routes.

25. **How is SQL injection prevented?**
    Parameterized queries with %s placeholders; user input never concatenated into SQL.

26. **How is CSRF protected?**
    Flask-WTF CSRFProtect validates a token on every state-changing form.

27. **How are product images handled?**
    Uploaded to static/uploads with allowed extensions and size limit; fallback placeholder image.

28. **Why soft delete products?**
    To preserve historical order records; deactivation keeps them out of the catalogue.

29. **How is stock prevented from going negative?**
    CHECK constraint on stock_quantity and server-side validation before update.

30. **How are order totals calculated?**
    From database prices at checkout, never trusted from frontend.

31. **What is the order lifecycle?**
    Pending -> Confirmed -> Shipped -> Delivered; cancellation allowed only in Pending/Confirmed.

32. **What payment methods are supported?**
    Cash on Delivery and simulated UPI/Card (demo only, no real credentials stored).

33. **How are low-stock products identified?**
    stock_quantity <= 5.

34. **What is the delivery charge rule?**
    Rs. 49 if subtotal < 500, otherwise free.

35. **How does the admin dashboard get data?**
    Direct SQL aggregates: revenue, orders, customers, products, pending, low stock, monthly sales via stored procedure.

36. **How is CSV export done?**
    Python's built-in csv module writes order rows to a downloadable file.

37. **What is the purpose of inventory_log?**
    Audit trail of stock changes, written by trigger.

38. **Why avoid duplicate stock deduction?**
    Only application logic changes stock; trigger only logs, never modifies stock.

39. **What is a composite unique constraint?**
    A constraint on multiple columns together, e.g. (user_id, product_id) in cart prevents duplicate cart lines.

40. **How is pagination implemented?**
    SQL LIMIT/OFFSET with total count for page links.

41. **What happens on transaction failure?**
    Rollback restores the database to its prior state.

42. **How are addresses preserved for orders?**
    delivery_address is stored as text snapshot in orders, independent of addresses table.