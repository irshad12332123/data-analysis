-- RetailLens schema. Run this once in an isolated Supabase project.
-- This script does not drop or truncate data.

CREATE TABLE IF NOT EXISTS public.retail_sales (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    receipt_id text UNIQUE NOT NULL,
    sale_date date NOT NULL,
    product_name text NOT NULL,
    category text NOT NULL,
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price numeric(12, 2) NOT NULL CHECK (unit_price >= 0)
);

CREATE INDEX IF NOT EXISTS idx_retail_sales_sale_date
    ON public.retail_sales (sale_date);

CREATE INDEX IF NOT EXISTS idx_retail_sales_category
    ON public.retail_sales (category);

-- The backend uses a trusted PostgreSQL connection. No anonymous access is
-- granted when the table is in Supabase's exposed public schema.
ALTER TABLE public.retail_sales ENABLE ROW LEVEL SECURITY;

