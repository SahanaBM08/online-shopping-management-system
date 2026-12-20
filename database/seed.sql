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
(1,1,'Wireless Bluetooth Headphones','Over-ear wireless headphones with soft cushioned earcups, an adjustable headband and built-in controls for music and calls.',3999.00,2799.00,25,'/static/images/products/headphones.jpg',1,1),
(2,1,'Smartphone 6.5 inch','Android smartphone with a 6.5-inch display, 128GB storage and a 48MP camera.',18999.00,15999.00,15,'/static/images/products/smartphone.jpg',1,1),
(3,1,'Laptop 15.6 inch','15.6-inch laptop with an Intel Core i5 processor, 8GB RAM, 512GB SSD and Windows 11.',54999.00,47999.00,8,'/static/images/products/laptop.jpg',1,1),
(4,1,'Smart Watch Pro','Smart watch with fitness tracking, heart-rate monitoring and a water-resistant square case.',4999.00,3499.00,20,'/static/images/products/smartwatch.jpg',0,1),
(5,1,'Wireless Mouse','Compact wireless mouse with a sculpted grip and a USB receiver for plug-and-play use.',999.00,699.00,40,'/static/images/products/wireless-mouse.jpg',0,1),
(6,1,'USB-C Fast Charger','25W USB-C fast charging adapter with a charging cable.',1299.00,899.00,3,'/static/images/products/usb-c-charger.jpg',0,1),
(7,2,'Men Cotton T-Shirt','Everyday crew-neck t-shirt made from soft 100% cotton.',799.00,499.00,50,'/static/images/products/men-cotton-tshirt.jpg',1,1),
(8,2,'Women Denim Jeans','Slim-fit denim jeans with stretchable fabric for all-day comfort.',2499.00,1799.00,30,'/static/images/products/women-denim-jeans.jpg',0,1),
(9,2,'Running Shoes','Lightweight running shoes with a breathable mesh upper and cushioned sole.',3499.00,2599.00,12,'/static/images/products/running-shoes.jpg',1,1),
(10,2,'Formal Shirt','Classic long-sleeve formal shirt for office and occasion wear.',1999.00,1399.00,25,'/static/images/products/formal-shirt.jpg',0,1),
(11,2,'Winter Jacket','Warm padded winter jacket with a high collar and front zip.',4999.00,3799.00,2,'/static/images/products/winter-jacket.jpg',0,1),
(12,2,'Sports Cap','Adjustable sports cap with a curved brim and breathable panels.',599.00,399.00,60,'/static/images/products/sports-cap.jpg',0,1),
(13,3,'Non-Stick Cookware Set','5-piece non-stick cookware set with frying pans and saucepans for everyday cooking.',3999.00,2999.00,18,'/static/images/products/cookware-set.jpg',1,1),
(14,3,'Electric Kettle','1.5-litre stainless steel electric kettle with a heat-resistant handle.',1499.00,1099.00,22,'/static/images/products/electric-kettle.jpg',0,1),
(15,3,'Bed Sheet Set','Cotton double bed sheet set with two matching pillow covers.',1999.00,1499.00,16,'/static/images/products/bed-sheet-set.jpg',0,1),
(16,3,'Wall Clock','Modern wooden wall clock, 12 inch, with a clean round dial.',1299.00,899.00,10,'/static/images/products/wall-clock.jpg',0,1),
(17,3,'LED Table Lamp','Adjustable LED table lamp with touch control and a folding neck.',1799.00,1299.00,5,'/static/images/products/table-lamp.jpg',0,1),
(18,3,'Vacuum Cleaner','Compact handheld vacuum cleaner for quick cleaning of home and car interiors.',5999.00,4499.00,4,'/static/images/products/vacuum-cleaner.jpg',0,1),
(19,4,'Programming in Python','Beginner-to-advanced Python programming book covering core concepts and practical projects.',699.00,549.00,35,'/static/images/products/python-book.jpg',1,1),
(20,4,'Data Structures Book','Comprehensive guide to data structures and algorithms with clear explanations and examples.',799.00,649.00,28,'/static/images/products/data-structures-book.jpg',0,1),
(21,4,'Notebook Pack','Pack of five 200-page ruled spiral notebooks in assorted colours.',499.00,349.00,45,'/static/images/products/notebook-pack.jpg',0,1),
(22,4,'Pen Set','Premium ballpoint pen set of ten pens for office and study use.',299.00,199.00,80,'/static/images/products/pen-set.jpg',0,1),
(23,4,'Desk Organizer','Wooden desk organizer with compartments for pens, notes and small supplies.',899.00,699.00,14,'/static/images/products/desk-organizer.jpg',0,1),
(24,4,'Scientific Calculator','Advanced scientific calculator with a large display and a wide range of functions.',1199.00,949.00,20,'/static/images/products/scientific-calculator.jpg',0,1),
(25,5,'Yoga Mat','Non-slip yoga mat, 6 mm thick, with a carry strap.',1299.00,899.00,25,'/static/images/products/yoga-mat.jpg',1,1),
(26,5,'Dumbbell Set','Pair of hex dumbbells (10 kg total) for home strength workouts.',2499.00,1899.00,10,'/static/images/products/dumbbell-set.jpg',0,1),
(27,5,'Cricket Bat','Kashmir willow cricket bat with a natural wood finish and comfortable grip.',2999.00,2299.00,7,'/static/images/products/cricket-bat.jpg',0,1),
(28,5,'Football','Size 5 football with durable stitched panels for training and matches.',1499.00,1099.00,15,'/static/images/products/football.jpg',0,1),
(29,5,'Skipping Rope','Speed skipping rope with foam handles and an adjustable cable.',499.00,349.00,30,'/static/images/products/skipping-rope.jpg',0,1),
(30,5,'Resistance Bands','Set of five resistance bands in graduated resistance levels.',999.00,699.00,2,'/static/images/products/resistance-bands.jpg',0,1),
(31,6,'Leather Wallet','Genuine leather bifold wallet with card slots and a note compartment.',1499.00,999.00,20,'/static/images/products/leather-wallet.jpg',1,1),
(32,6,'Analog Watch','Classic analog wrist watch with a leather strap and a clean dial.',2999.00,2199.00,12,'/static/images/products/analog-watch.jpg',0,1),
(33,6,'Sunglasses','Polarised UV-protected sunglasses with a classic wayfarer-style frame.',1999.00,1399.00,18,'/static/images/products/sunglasses.jpg',0,1),
(34,6,'Backpack','30-litre travel backpack with a padded laptop compartment and front pocket.',2499.00,1799.00,14,'/static/images/products/backpack.jpg',0,1),
(35,6,'Belt','Reversible leather belt with a metal buckle.',999.00,699.00,25,'/static/images/products/belt.jpg',0,1),
(36,6,'Earrings Set','Fashion jewellery earrings set with elegant drop designs and a gold-tone finish.',799.00,499.00,30,'/static/images/products/earrings-set.jpg',0,1);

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
