SELECT setval(pg_get_serial_sequence('roles', 'role_id'), COALESCE(MAX(role_id), 1), COUNT(*) > 0) FROM roles;
SELECT setval(pg_get_serial_sequence('users', 'user_id'), COALESCE(MAX(user_id), 1), COUNT(*) > 0) FROM users;
SELECT setval(pg_get_serial_sequence('products', 'product_id'), COALESCE(MAX(product_id), 1), COUNT(*) > 0) FROM products;
SELECT setval(pg_get_serial_sequence('sizes', 'size_id'), COALESCE(MAX(size_id), 1), COUNT(*) > 0) FROM sizes;
SELECT setval(pg_get_serial_sequence('stock_items', 'stock_item_id'), COALESCE(MAX(stock_item_id), 1), COUNT(*) > 0) FROM stock_items;
SELECT setval(pg_get_serial_sequence('orders', 'order_id'), COALESCE(MAX(order_id), 1), COUNT(*) > 0) FROM orders;
SELECT setval(pg_get_serial_sequence('order_items', 'order_item_id'), COALESCE(MAX(order_item_id), 1), COUNT(*) > 0) FROM order_items;
