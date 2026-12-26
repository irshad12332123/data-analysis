# RetailLens — Retail Sales Analytics

RetailLens is a local industrial-training demonstration: a React dashboard reads synthetic or uploaded retail receipts from PostgreSQL through a Flask API and calculates revenue, orders, units sold, monthly revenue, category revenue, top products and recent sales. It also preprocesses CSV uploads, derives statistical insights, and generates filtered PDF reports.

The dataset is deliberately synthetic and is not evidence of real market demand. One row represents one receipt containing one product type. Revenue means gross sales revenue; the model does not include tax, discounts, costs, returns or inventory.

## Stack

- React + TypeScript + Vite, Tailwind CSS and Recharts
- Python 3 + Flask + psycopg, Pandas, ReportLab, and PyJWT
- Supabase Auth email/password identity; Flask and PostgreSQL profile roles
- Supabase PostgreSQL, accessed only by the backend through `DATABASE_URL`

## Setup

1. Create or select an isolated Supabase project. Do not use a client database without approval.
2. In the Supabase SQL editor, run `database/001_schema.sql`, `database/002_seed.sql`, `database/003_auth_profiles.sql`, and `database/004_datasets.sql` in that order. These scripts do not delete sales records. Browser roles have no direct access to the profile table.
3. Copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL`, `SUPABASE_URL`, and `SUPABASE_ANON_KEY`. Existing backend `DATABASE_JWKS_URL` and `DATABASE_PUBLISHABLE_KEY` values are also accepted, so you need not duplicate them. The browser needs no `.env` file or Supabase key. Flask handles email/password requests and stores session tokens in HttpOnly cookies. Do not put database credentials or service keys in frontend variables.
4. Optionally run `database/verify.sql` in the SQL editor to inspect counts and totals.

Enable the Email provider in Supabase Authentication. For local sign-up, set the Site URL to `http://localhost:5173` and add `http://localhost:5173/**` to Redirect URLs. Sign up one account, then bootstrap its admin role once in the SQL editor:

```sql
UPDATE public.user_profiles SET role = 'admin', updated_at = now()
WHERE email = 'your-admin-email@example.com';
```

New accounts start as `viewer`. Viewers can read dashboards, datasets, insights, and reports. Analysts can also upload datasets. Admins can upload and manage roles in the header. Flask validates the Supabase access token from an HttpOnly cookie and checks the current role on every protected API request. Refresh tokens stay in a separate HttpOnly cookie. `/api/health` remains public. Cookies use `SameSite=Lax`; set `COOKIE_SECURE=1` on the server when serving over HTTPS. Keep the app local until live security and deployment settings are reviewed.

The `DATABASE_URL` value must start with `postgresql://` or `postgres://`. A Supabase HTTPS project URL and publishable/secret API keys are different credentials and cannot be used by `psycopg`. In the Supabase dashboard, use the project's **Connect** menu to copy its PostgreSQL connection string (or compatible pooler URI), then enter its password locally in `backend/.env`. Do not share the URI or password in chat. If the direct database host is unreachable, select the pooler connection string shown for that project.

### Install backend dependencies

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Start the app

```bash
cd frontend
npm install
npm run dev
```

`npm run dev` starts the current Flask API on `127.0.0.1:5000`, checks that `/api/me` exists, then starts Vite on port 5173. Stop any old Flask or Vite processes using those ports before starting it. If you prefer separate terminals, start Flask with `cd backend && .venv/bin/python -m flask --app app run --port 5000`, then run `npm run dev:web` in `frontend/`. Vite proxies `/api` to Flask.

### Deploying Frontend on Vercel

When deploying `frontend/` to Vercel while hosting the Flask API separately:

1. In Vercel project settings (Root Directory: `frontend`), set `"VITE_API_BASE_URL"` to your deployed HTTPS Flask backend origin (e.g. `https://your-api.example.com`, no trailing slash). See [frontend/.env.example](frontend/.env.example).
2. On the Flask backend, set `"FRONTEND_ORIGIN"` to your Vercel URL (e.g. `https://your-app.vercel.app`), `"COOKIE_SECURE"` to `"1"`, and `"COOKIE_SAMESITE"` to `"None"` so HttpOnly session cookies are accepted cross-origin.

## Verification

```bash
cd backend
source .venv/bin/activate
python -m pytest

cd ../frontend
npm run build
```

`GET /api/health` checks both Flask and the database. Without a configured database, the dashboard intentionally shows a useful error state; it does not pretend fixture data is live.

If the frontend displays HTTP 503, check `http://127.0.0.1:5000/api/health` first. A 503 there means Flask could not connect to PostgreSQL; verify the URI scheme, host, password, database and network access, then restart Flask. The frontend dev server alone cannot supply database data.

If sign-up or login shows a **404** for `/api/me` or `/api/auth/signup`, the browser is reaching an old or incorrect API server. Stop the running dev servers and restart with `cd frontend && npm run dev`. A healthy unauthenticated `/api/me` returns **401**; sign-up with an invalid body returns **400**, which confirms the route exists. If sign-up then returns a Supabase error, check the server-side Auth values in `backend/.env` and the Supabase Email provider settings.

## API

- `GET /api/health` (public)
- `POST /api/auth/login`, `/api/auth/signup`, `/api/auth/refresh`, `/api/auth/logout` (server-side Supabase Auth)
- `GET /api/me`, `/api/filters?dataset_id=<uuid>`, `/api/dashboard?...`, `/api/datasets`, and `/api/reports/pdf?...` (session cookie)
- `POST /api/datasets/upload` (analyst/admin session cookie, multipart CSV)
- `GET /api/admin/users` and `PATCH /api/admin/users/<id>/role` (admin session cookie)

Browser mutation requests send `X-Requested-With: RetailLens` as a same-origin request check. The frontend retries once through `/api/auth/refresh` when an access cookie expires.

The sample dataset ID is `00000000-0000-0000-0000-000000000001`; omitting `dataset_id` selects it. Date bounds are inclusive. Invalid or reversed dates return HTTP 400. An empty valid filter returns zero KPIs and empty arrays. The dashboard and report use the same dataset-scoped SQL aggregates.

## Upload a dataset

Use the **Dataset upload** section to choose or drop a CSV. A downloadable template is included in the UI. Required columns are:

```csv
receipt_id,sale_date,product_name,category,quantity,unit_price
R001,2026-01-01,Laptop,Electronics,2,45000
```

Each row represents one receipt containing one product type. Dates use `YYYY-MM-DD`; quantity must be a positive whole number; unit price must be non-negative with at most two decimal places. UTF-8 CSV files are limited to **5 MB and 20,000 data rows**. Text is trimmed, exact duplicate rows are removed, malformed rows are counted and reported (first 20 shown), and conflicting values for one receipt ID reject the whole upload. Valid rows are inserted with their dataset metadata in one transaction. No missing quantity or price is replaced with zero. Receipt IDs are unique within each dataset; the synthetic sample is never mixed with uploads.

After upload, the new dataset is selected automatically. Changing datasets resets the date/category filters to that dataset's bounds. **Key Insights** are computed from the selected aggregates. Month rankings and growth use complete calendar months only; growth needs two consecutive complete months with non-zero prior revenue. The **Generate Report** button downloads a ReportLab PDF with those same filtered KPIs, charts, insights, and data-quality counts.

Access is enforced in Flask; the SQL migration revokes direct browser-role access to `user_profiles`. Keep the API bound to `127.0.0.1` for local use.

## KPI formulas

- Gross revenue = `SUM(quantity * unit_price)`
- Orders = `COUNT(*)` because each row is one receipt
- Units sold = `SUM(quantity)`
- Average order value = revenue / orders, or zero when there are no matching rows

## Presentation and demo

The editable presentation content is in [`presentation/slides.md`](presentation/slides.md). It contains placeholders for student and institution details and asks for real screenshots/values after the live database is configured. See [`presentation/demo-script.md`](presentation/demo-script.md) for the 3–5 minute walkthrough.

## Current verification limit

The backend suite passed **45 tests** and the frontend build passed using a shared Python 3.12 runtime with Pandas, ReportLab, pypdf, and PyJWT. Package registry DNS was unavailable, so the new backend packages could not be installed into the project's Python 3.14 virtualenv in this workspace. Run `pip install -r requirements.txt` when package access is available. The `003_auth_profiles.sql` and `004_datasets.sql` migrations and a live sign-in/upload/report round trip still need to be run against a reachable Supabase project. No live authentication or persistence claim is made.

# data-analysis
