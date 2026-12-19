USE shopsphere_db;

-- Users (1 admin + 5 customers)
INSERT IGNORE INTO users (user_id, full_name, email, phone, password_hash, role) VALUES
(1, 'ShopSphere Admin', 'admin@shopsphere.com', '9000000001', 'scrypt:32768:8:1$FWuf1KamWk5jHVht$f5e6c4bf9079befa37d453f1b5405bba422a918d804f46840270208c542e1e6a357f238e71b5e626ba9d5b71ce0992aca8bbbeb010f2370075d842022d529093', 'admin'),
(2, 'Rahul Sharma', 'customer@shopsphere.com', '9876543210', 'scrypt:32768:8:1$bsas96w64UuGIVq9$6990d2d65269466d8d526a98561f395e59210aca49f221129cc616100d5defe51ca03783ded6f0d0abe903f79b2f62a12b1351db575fc9b1201a8b70b86e81ec', 'customer'),
(3, 'Priya Verma', 'priya@shopsphere.com', '9876543211', 'scrypt:32768:8:1$bsas96w64UuGIVq9$6990d2d65269466d8d526a98561f395e59210aca49f221129cc616100d5defe51ca03783ded6f0d0abe903f79b2f62a12b1351db575fc9b1201a8b70b86e81ec', 'customer'),
(4, 'Amit Patel', 'amit@shopsphere.com', '9876543212', 'scrypt:32768:8:1$bsas96w64UuGIVq9$6990d2d65269466d8d526a98561f395e59210aca49f221129cc616100d5defe51ca03783ded6f0d0abe903f79b2f62a12b1351db575fc9b1201a8b70b86e81ec', 'customer'),
(5, 'Sneha Reddy', 'sneha@shopsphere.com', '9876543213', 'scrypt:32768:8:1$bsas96w64UuGIVq9$6990d2d65269466d8d526a98561f395e59210aca49f221129cc616100d5defe51ca03783ded6f0d0abe903f79b2f62a12b1351db575fc9b1201a8b70b86e81ec', 'customer'),
(6, 'Karan Singh', 'karan@shopsphere.com', '9876543214', 'scrypt:32768:8:1$bsas96w64UuGIVq9$6990d2d65269466d8d526a98561f395e59210aca49f221129cc616100d5defe51ca03783ded6f0d0abe903f79b2f62a12b1351db575fc9b1201a8b70b86e81ec', 'customer');

-- Categories
INSERT IGNORE INTO categories (category_id, category_name, description) VALUES
(1, 'Electronics', 'Smartphones, laptops, accessories and gadgets'),
(2, 'Fashion', 'Clothing, footwear and accessories'),
(3, 'Home and Kitchen', 'Home appliances, cookware and decor'),
(4, 'Books and Stationery', 'Books, notebooks and office supplies'),
(5, 'Sports and Fitness', 'Sports equipment and fitness gear'),
(6, 'Accessories', 'Bags, watches, jewellery and more');

-- Products (36)
INSERT IGNORE INTO products (product_id, category_id, product_name, description, original_price, selling_price, stock_quantity, image_path, is_featured, is_active) VALUES
(1,1,'Wireless Bluetooth Headphones','Premium over-ear headphones with noise cancellation and 30hr battery.',3999.00,2799.00,25,'/static/images/products/cat1.jpg',1,1),
(2,1,'Smartphone 6.5 inch','Android smartphone with 128GB storage and 48MP camera.',18999.00,15999.00,15,'/static/images/products/cat1.jpg',1,1),
(3,1,'Laptop 15.6 inch','Intel i5, 8GB RAM, 512GB SSD, Windows 11.',54999.00,47999.00,8,'/static/images/products/cat1.jpg',1,1),
(4,1,'Smart Watch Pro','Fitness tracking, heart rate monitor, waterproof.',4999.00,3499.00,20,'/static/images/products/cat1.jpg',0,1),
(5,1,'Wireless Mouse','Ergonomic wireless mouse with USB receiver.',999.00,699.00,40,'/static/images/products/cat1.jpg',0,1),
(6,1,'USB-C Fast Charger','25W fast charging adapter with cable.',1299.00,899.00,3,'/static/images/products/cat1.jpg',0,1),
(7,2,'Men Cotton T-Shirt','Comfortable 100% cotton t-shirt.',799.00,499.00,50,'/static/images/products/cat2.jpg',1,1),
(8,2,'Women Denim Jeans','Slim fit stretchable denim jeans.',2499.00,1799.00,30,'/static/images/products/cat2.jpg',0,1),
(9,2,'Running Shoes','Lightweight running shoes with cushioned sole.',3499.00,2599.00,12,'/static/images/products/cat2.jpg',1,1),
(10,2,'Formal Shirt','Classic formal shirt for office wear.',1999.00,1399.00,25,'/static/images/products/cat2.jpg',0,1),
(11,2,'Winter Jacket','Warm padded winter jacket.',4999.00,3799.00,2,'/static/images/products/cat2.jpg',0,1),
(12,2,'Sports Cap','Adjustable sports cap.',599.00,399.00,60,'/static/images/products/cat2.jpg',0,1),
(13,3,'Non-Stick Cookware Set','5-piece non-stick cookware set.',3999.00,2999.00,18,'/static/images/products/cat3.jpg',1,1),
(14,3,'Electric Kettle','1.5L stainless steel electric kettle.',1499.00,1099.00,22,'/static/images/products/cat3.jpg',0,1),
(15,3,'Bed Sheet Set','Cotton double bed sheet with 2 pillow covers.',1999.00,1499.00,16,'/static/images/products/cat3.jpg',0,1),
(16,3,'Wall Clock','Modern wooden wall clock 12 inch.',1299.00,899.00,10,'/static/images/products/cat3.jpg',0,1),
(17,3,'LED Table Lamp','Adjustable LED desk lamp with touch control.',1799.00,1299.00,5,'/static/images/products/cat3.jpg',0,1),
(18,3,'Vacuum Cleaner','Compact handheld vacuum cleaner.',5999.00,4499.00,4,'/static/images/products/cat3.jpg',0,1),
(19,4,'Programming in Python','Beginner to advanced Python programming book.',699.00,549.00,35,'/static/images/products/cat4.jpg',1,1),
(20,4,'Data Structures Book','Comprehensive data structures and algorithms.',799.00,649.00,28,'/static/images/products/cat4.jpg',0,1),
(21,4,'Notebook Pack','Pack of 5 ruled notebooks 200 pages.',499.00,349.00,45,'/static/images/products/cat4.jpg',0,1),
(22,4,'Pen Set','Premium ballpoint pen set of 10.',299.00,199.00,80,'/static/images/products/cat4.jpg',0,1),
(23,4,'Desk Organizer','Wooden desk organizer with compartments.',899.00,699.00,14,'/static/images/products/cat4.jpg',0,1),
(24,4,'Scientific Calculator','Advanced scientific calculator.',1199.00,949.00,20,'/static/images/products/cat4.jpg',0,1),
(25,5,'Yoga Mat','Non-slip yoga mat 6mm thick.',1299.00,899.00,25,'/static/images/products/cat5.jpg',1,1),
(26,5,'Dumbbell Set','Adjustable dumbbell set 10kg.',2499.00,1899.00,10,'/static/images/products/cat5.jpg',0,1),
(27,5,'Cricket Bat','Kashmir willow cricket bat.',2999.00,2299.00,7,'/static/images/products/cat5.jpg',0,1),
(28,5,'Football','Size 5 professional football.',1499.00,1099.00,15,'/static/images/products/cat5.jpg',0,1),
(29,5,'Skipping Rope','Speed skipping rope with counter.',499.00,349.00,30,'/static/images/products/cat5.jpg',0,1),
(30,5,'Resistance Bands','Set of 5 resistance bands.',999.00,699.00,2,'/static/images/products/cat5.jpg',0,1),
(31,6,'Leather Wallet','Genuine leather bifold wallet.',1499.00,999.00,20,'/static/images/products/cat6.jpg',1,1),
(32,6,'Analog Watch','Classic analog wrist watch.',2999.00,2199.00,12,'/static/images/products/cat6.jpg',0,1),
(33,6,'Sunglasses','UV protected polarized sunglasses.',1999.00,1399.00,18,'/static/images/products/cat6.jpg',0,1),
(34,6,'Backpack','30L travel backpack with laptop compartment.',2499.00,1799.00,14,'/static/images/products/cat6.jpg',0,1),
(35,6,'Belt','Reversible leather belt.',999.00,699.00,25,'/static/images/products/cat6.jpg',0,1),
(36,6,'Earrings Set','Fashion jewellery earrings set.',799.00,499.00,30,'/static/images/products/cat6.jpg',0,1);

-- Addresses
INSERT IGNORE INTO addresses (address_id, user_id, address_line, city, state, pin_code, phone, is_default) VALUES
(1,2,'12 MG Road','Bengaluru','Karnataka','560001','9876543210',1),
(2,3,'45 Park Street','Kolkata','West Bengal','700016','9876543211',1),
(3,4,'78 SG Highway','Ahmedabad','Gujarat','380015','9876543212',1);

-- Orders (10 sample orders)
INSERT IGNORE INTO orders (order_id, user_id, order_date, subtotal, delivery_charge, total_amount, order_status, delivery_address, delivery_phone) VALUES
(1,2,'2026-11-01 10:30:00',3498.00,49.00,3547.00,'Delivered','12 MG Road, Bengaluru, Karnataka - 560001','9876543210'),
(2,2,'2026-11-05 14:15:00',15999.00,0.00,15999.00,'Shipped','12 MG Road, Bengaluru, Karnataka - 560001','9876543210'),
(3,3,'2026-11-08 09:00:00',2599.00,49.00,2648.00,'Confirmed','45 Park Street, Kolkata, West Bengal - 700016','9876543211'),
(4,4,'2026-11-10 16:45:00',499.00,49.00,548.00,'Pending','78 SG Highway, Ahmedabad, Gujarat - 380015','9876543212'),
(5,5,'2026-11-12 11:20:00',1799.00,49.00,1848.00,'Delivered','Hyderabad, Telangana - 500001','9876543213'),
(6,6,'2026-11-15 13:00:00',999.00,49.00,1048.00,'Cancelled','Jaipur, Rajasthan - 302001','9876543214'),
(7,3,'2026-11-18 10:10:00',649.00,49.00,698.00,'Delivered','45 Park Street, Kolkata, West Bengal - 700016','9876543211'),
(8,4,'2026-11-20 15:30:00',3799.00,0.00,3799.00,'Confirmed','78 SG Highway, Ahmedabad, Gujarat - 380015','9876543212'),
(9,2,'2026-11-22 12:00:00',699.00,49.00,748.00,'Pending','12 MG Road, Bengaluru, Karnataka - 560001','9876543210'),
(10,5,'2026-11-25 17:45:00',4499.00,0.00,4499.00,'Shipped','Hyderabad, Telangana - 500001','9876543213');

-- Order items
INSERT IGNORE INTO order_items (order_item_id, order_id, product_id, quantity, unit_price) VALUES
(1,1,1,1,2799.00),(2,1,5,1,699.00),
(3,2,2,1,15999.00),
(4,3,9,1,2599.00),
(5,4,7,1,499.00),
(6,5,8,1,1799.00),
(7,6,31,1,999.00),
(8,7,20,1,649.00),
(9,8,11,1,3799.00),
(10,9,6,1,699.00),
(11,10,18,1,4499.00);

-- Payments
INSERT IGNORE INTO payments (payment_id, order_id, payment_method, amount, payment_status, payment_date) VALUES
(1,1,'Cash on Delivery',3547.00,'Paid','2026-11-01 10:30:00'),
(2,2,'Simulated UPI Payment',15999.00,'Paid','2026-11-05 14:15:00'),
(3,3,'Cash on Delivery',2648.00,'Paid','2026-11-08 09:00:00'),
(4,4,'Simulated Card Payment',548.00,'Pending','2026-11-10 16:45:00'),
(5,5,'Cash on Delivery',1848.00,'Paid','2026-11-12 11:20:00'),
(6,6,'Simulated UPI Payment',1048.00,'Cancelled','2026-11-15 13:00:00'),
(7,7,'Cash on Delivery',698.00,'Paid','2026-11-18 10:10:00'),
(8,8,'Simulated Card Payment',3799.00,'Paid','2026-11-18 10:10:00'),
(9,9,'Cash on Delivery',748.00,'Pending','2026-11-22 12:00:00'),
(10,10,'Simulated UPI Payment',4499.00,'Paid','2026-11-25 17:45:00');
-- Adjust stock for seeded order items
UPDATE products SET stock_quantity = GREATEST(stock_quantity - 1, 0) WHERE product_id IN (1,5,2,9,7,8,31,20,11,6,18);
