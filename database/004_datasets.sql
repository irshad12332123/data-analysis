-- Non-destructive dataset isolation migration. Run after 001_schema.sql and 002_seed.sql.
-- Existing synthetic receipts remain in the fixed sample dataset.
CREATE TABLE IF NOT EXISTS public.datasets (
    id uuid PRIMARY KEY,
    name text NOT NULL,
    filename text,
    is_synthetic boolean NOT NULL DEFAULT false,
    total_rows integer NOT NULL DEFAULT 0,
    valid_rows integer NOT NULL DEFAULT 0,
    duplicates_removed integer NOT NULL DEFAULT 0,
    invalid_rows integer NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.datasets ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.datasets FROM anon, authenticated;

INSERT INTO public.datasets (id, name, filename, is_synthetic)
VALUES ('00000000-0000-0000-0000-000000000001', 'Synthetic sample', NULL, true)
ON CONFLICT (id) DO NOTHING;

ALTER TABLE public.retail_sales
    ADD COLUMN IF NOT EXISTS dataset_id uuid NOT NULL
    DEFAULT '00000000-0000-0000-0000-000000000001'
    REFERENCES public.datasets(id);

UPDATE public.datasets
SET total_rows = (SELECT COUNT(*)::integer FROM public.retail_sales
                  WHERE dataset_id = '00000000-0000-0000-0000-000000000001'),
    valid_rows = (SELECT COUNT(*)::integer FROM public.retail_sales
                  WHERE dataset_id = '00000000-0000-0000-0000-000000000001')
WHERE id = '00000000-0000-0000-0000-000000000001';

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'public.retail_sales'::regclass
          AND conname = 'retail_sales_receipt_id_key'
    ) THEN
        ALTER TABLE public.retail_sales DROP CONSTRAINT retail_sales_receipt_id_key;
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'public.retail_sales'::regclass
          AND conname = 'retail_sales_dataset_receipt_key'
    ) THEN
        ALTER TABLE public.retail_sales
            ADD CONSTRAINT retail_sales_dataset_receipt_key UNIQUE (dataset_id, receipt_id);
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_retail_sales_dataset_date
    ON public.retail_sales (dataset_id, sale_date);
CREATE INDEX IF NOT EXISTS idx_retail_sales_dataset_category
    ON public.retail_sales (dataset_id, category);
