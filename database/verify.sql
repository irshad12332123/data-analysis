-- Read-only verification queries after 004_datasets.sql.
SELECT id, name, is_synthetic, total_rows, valid_rows,
       duplicates_removed, invalid_rows
FROM public.datasets
ORDER BY is_synthetic DESC, created_at DESC;

-- Verify the original synthetic sample independently from uploaded datasets.
SELECT COUNT(*) AS row_count,
       MIN(sale_date) AS min_date,
       MAX(sale_date) AS max_date,
       ROUND(COALESCE(SUM(quantity * unit_price), 0), 2) AS gross_revenue,
       COALESCE(SUM(quantity), 0) AS units_sold,
       ROUND(COALESCE(SUM(quantity * unit_price) / NULLIF(COUNT(*), 0), 0), 2) AS average_order_value
FROM public.retail_sales
WHERE dataset_id = '00000000-0000-0000-0000-000000000001';

SELECT category, COUNT(*) AS orders,
       ROUND(SUM(quantity * unit_price), 2) AS gross_revenue
FROM public.retail_sales
WHERE dataset_id = '00000000-0000-0000-0000-000000000001'
GROUP BY category
ORDER BY category;

SELECT COUNT(*) AS invalid_rows
FROM public.retail_sales
WHERE quantity <= 0 OR unit_price < 0;

SELECT dataset_id, receipt_id, COUNT(*) AS duplicate_count
FROM public.retail_sales
GROUP BY dataset_id, receipt_id
HAVING COUNT(*) > 1;
