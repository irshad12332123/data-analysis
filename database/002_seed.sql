-- Deterministic synthetic seed: 720 receipts from 2026-01-01 through 2026-06-30.
-- Re-running this script is safe because receipt_id is stable and conflicts do
-- nothing. It never deletes or truncates existing data.

WITH product_catalog(product_no, product_name, category, base_price) AS (
    VALUES
        (1, 'Wireless Mouse', 'Electronics', 899.00::numeric),
        (2, 'USB-C Charger', 'Electronics', 1299.00::numeric),
        (3, 'Notebook Set', 'Stationery', 249.00::numeric),
        (4, 'Gel Pen Pack', 'Stationery', 149.00::numeric),
        (5, 'Cotton T-Shirt', 'Apparel', 699.00::numeric),
        (6, 'Canvas Sneakers', 'Apparel', 1599.00::numeric),
        (7, 'Coffee Beans', 'Grocery', 499.00::numeric),
        (8, 'Breakfast Cereal', 'Grocery', 329.00::numeric),
        (9, 'LED Desk Lamp', 'Home & Living', 1099.00::numeric),
        (10, 'Storage Basket', 'Home & Living', 449.00::numeric),
        (11, 'Bluetooth Speaker', 'Electronics', 1899.00::numeric),
        (12, 'Water Bottle', 'Home & Living', 399.00::numeric)
), generated AS (
    SELECT
        n,
        (DATE '2026-01-01' + (n % 181))::date AS sale_date,
        ((n % 12) + 1)::integer AS product_no,
        (1 + ((n * 7) % 5))::integer AS quantity,
        (1 + ((n * 11) % 9))::numeric / 100 AS price_adjustment
    FROM generate_series(0, 719) AS series(n)
)
INSERT INTO public.retail_sales
    (receipt_id, sale_date, product_name, category, quantity, unit_price)
SELECT
    'RL-' || lpad(g.n::text, 4, '0'),
    g.sale_date,
    p.product_name,
    p.category,
    g.quantity,
    ROUND(p.base_price * (1 + g.price_adjustment), 2)
FROM generated AS g
JOIN product_catalog AS p ON p.product_no = g.product_no
ON CONFLICT DO NOTHING;

