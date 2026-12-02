-- Только для пустой учебной базы после schema.sql.

BEGIN;

DO $$ BEGIN

    IF EXISTS (SELECT 1 FROM roles) OR EXISTS (SELECT 1 FROM users) OR EXISTS (SELECT 1 FROM products) OR EXISTS (SELECT 1 FROM sizes) OR EXISTS (SELECT 1 FROM stock_items) OR EXISTS (SELECT 1 FROM orders) OR EXISTS (SELECT 1 FROM order_items) THEN

        RAISE EXCEPTION 'База уже содержит данные. seed.sql выполнять не нужно.';

    END IF;

END $$;

INSERT INTO roles (role_id, role_name) VALUES
    ('1', 'admin'),
    ('2', 'manager'),
    ('3', 'user');

INSERT INTO users (user_id, last_name, first_name, middle_name, login, role_id) VALUES
    ('1', 'Иванов', 'Иван', 'Иванович', 'admin', '1'),
    ('2', 'Петров', 'Александр', 'Олегович', 'manager', '2'),
    ('3', 'Сидоров', 'Максим', 'Андреевич', 'user', '3'),
    ('4', 'Смирнова', 'Анна', 'Игоревна', 'smirnova', '3');

INSERT INTO products (product_id, category, subcategory, manufacturer, name, image_path, composition, description, price) VALUES
    ('1', 'Кроссовки', 'Повседневные', 'Nike', 'Air Max 90', NULL, 'Текстиль', 'Повседневные кроссовки', '9500'),
    ('2', 'Кроссовки', 'Повседневные', 'Adidas', 'Campus', NULL, 'Замша', 'Удобные кроссовки', '8000'),
    ('3', 'Кеды', 'Классические', 'Converse', 'Chuck Taylor', NULL, 'Текстиль', 'Классические кеды', '5500'),
    ('4', 'Ботинки', 'Зимние', 'Timberland', 'Classic', NULL, 'Кожа', 'Зимние ботинки', '12000'),
    ('5', 'Кроссовки', 'Спортивные', 'Puma', 'Suede', NULL, 'Замша', 'Спортивная обувь', '6500'),
    ('6', 'Туфли', 'Классические', 'ECCO', 'Citytray', NULL, 'Кожа', 'Мужские туфли', '10500');

INSERT INTO sizes (size_id, size_value) VALUES
    ('1', '36'),
    ('2', '37'),
    ('3', '38'),
    ('4', '39'),
    ('5', '40'),
    ('6', '41'),
    ('7', '42'),
    ('8', '43'),
    ('9', '44');

INSERT INTO stock_items (stock_item_id, product_id, size_id, quantity) VALUES
    ('1', '1', '5', '5'),
    ('2', '1', '6', '4'),
    ('3', '1', '7', '6'),
    ('4', '2', '5', '4'),
    ('5', '2', '6', '5'),
    ('6', '2', '7', '3'),
    ('7', '3', '5', '2'),
    ('8', '3', '6', '3'),
    ('9', '3', '7', '4'),
    ('10', '4', '5', '3'),
    ('11', '4', '6', '4'),
    ('12', '4', '7', '2'),
    ('13', '5', '5', '1'),
    ('14', '5', '6', '1'),
    ('15', '5', '7', '1'),
    ('16', '6', '5', '0'),
    ('17', '6', '6', '1'),
    ('18', '6', '7', '1');

INSERT INTO orders (order_id, order_date, user_id) VALUES
    ('1', (date_trunc('month', CURRENT_DATE) - INTERVAL '15 days')::date, '3'),
    ('2', (date_trunc('month', CURRENT_DATE) - INTERVAL '7 days')::date, '4'),
    ('3', CURRENT_DATE, '3'),
    ('4', (date_trunc('month', CURRENT_DATE) - INTERVAL '2 months')::date, '4');

INSERT INTO order_items (order_item_id, order_id, stock_item_id, quantity, unit_price) VALUES
    ('1', '1', '2', '1', '9500'),
    ('2', '1', '4', '1', '8000'),
    ('3', '2', '3', '2', '9500'),
    ('4', '3', '7', '1', '4125'),
    ('5', '4', '10', '1', '12000');

SELECT setval(pg_get_serial_sequence('roles', 'role_id'), COALESCE(MAX(role_id), 1), COUNT(*) > 0) FROM roles;

SELECT setval(pg_get_serial_sequence('users', 'user_id'), COALESCE(MAX(user_id), 1), COUNT(*) > 0) FROM users;

SELECT setval(pg_get_serial_sequence('products', 'product_id'), COALESCE(MAX(product_id), 1), COUNT(*) > 0) FROM products;

SELECT setval(pg_get_serial_sequence('sizes', 'size_id'), COALESCE(MAX(size_id), 1), COUNT(*) > 0) FROM sizes;

SELECT setval(pg_get_serial_sequence('stock_items', 'stock_item_id'), COALESCE(MAX(stock_item_id), 1), COUNT(*) > 0) FROM stock_items;

SELECT setval(pg_get_serial_sequence('orders', 'order_id'), COALESCE(MAX(order_id), 1), COUNT(*) > 0) FROM orders;

SELECT setval(pg_get_serial_sequence('order_items', 'order_item_id'), COALESCE(MAX(order_item_id), 1), COUNT(*) > 0) FROM order_items;

COMMIT;
