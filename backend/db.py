"""PostgreSQL access for RetailLens. Credentials stay server-side."""

from __future__ import annotations

import os
from uuid import UUID
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import psycopg
from dotenv import load_dotenv

from analytics import SAMPLE_DATASET_ID, money

load_dotenv()


def supabase_url() -> str:
    configured = os.getenv("SUPABASE_URL", "").rstrip("/")
    if configured:
        return configured
    jwks = urlsplit(os.getenv("DATABASE_JWKS_URL", ""))
    if jwks.scheme == "https" and jwks.netloc and jwks.path == "/auth/v1/.well-known/jwks.json":
        return urlunsplit((jwks.scheme, jwks.netloc, "", "", ""))
    return ""


def supabase_publishable_key() -> str:
    return os.getenv("SUPABASE_ANON_KEY") or os.getenv("DATABASE_PUBLISHABLE_KEY", "")


def get_connection() -> psycopg.Connection[Any]:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured")
    if urlsplit(database_url).scheme not in {"postgresql", "postgres"}:
        raise RuntimeError("DATABASE_URL must be a PostgreSQL connection URI, not an HTTPS API URL")
    return psycopg.connect(database_url)


ROLES = {"viewer", "analyst", "admin"}
PROFILE_COLUMNS = "id, email, full_name, role, created_at, updated_at"


def _profile(row):
    return {"id": str(row[0]), "email": row[1], "full_name": row[2], "role": row[3],
            "created_at": row[4].isoformat(), "updated_at": row[5].isoformat()}


def ensure_user_profile(conn, user_id: str, email: str, full_name: str | None = None):
    uid = UUID(user_id)
    with conn.cursor() as cur:
        cur.execute(f"SELECT {PROFILE_COLUMNS} FROM public.user_profiles WHERE id = %s", (uid,))
        row = cur.fetchone()
        if row is None:
            cur.execute("INSERT INTO public.user_profiles (id, email, full_name) VALUES (%s, %s, %s) ON CONFLICT (id) DO NOTHING",
                        (uid, email, full_name))
            cur.execute(f"SELECT {PROFILE_COLUMNS} FROM public.user_profiles WHERE id = %s", (uid,))
            row = cur.fetchone()
    if row is None:
        raise RuntimeError("Unable to provision profile")
    return _profile(row)


def list_user_profiles(conn):
    with conn.cursor() as cur:
        cur.execute(f"SELECT {PROFILE_COLUMNS} FROM public.user_profiles ORDER BY created_at, email")
        return [_profile(row) for row in cur.fetchall()]


def update_user_role(conn, user_id: str, role: str):
    if role not in ROLES:
        raise ValueError("Invalid role")
    with conn.cursor() as cur:
        cur.execute(f"UPDATE public.user_profiles SET role = %s, updated_at = now() WHERE id = %s RETURNING {PROFILE_COLUMNS}",
                    (role, UUID(user_id)))
        row = cur.fetchone()
    return _profile(row) if row else None


def where_clause(filters: dict[str, Any]) -> tuple[str, list[Any]]:
    clauses: list[str] = ["dataset_id = %s"]
    params: list[Any] = [filters.get("dataset_id", SAMPLE_DATASET_ID)]
    if filters.get("start_date"):
        clauses.append("sale_date >= %s")
        params.append(filters["start_date"])
    if filters.get("end_date"):
        clauses.append("sale_date <= %s")
        params.append(filters["end_date"])
    if filters.get("category"):
        clauses.append("category = %s")
        params.append(filters["category"])
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", params


def fetch_filters(conn: psycopg.Connection[Any], dataset_id: UUID = SAMPLE_DATASET_ID) -> dict[str, Any]:
    with conn.cursor() as cur:
        cur.execute("SELECT DISTINCT category FROM public.retail_sales WHERE dataset_id = %s ORDER BY category", (dataset_id,))
        categories = [row[0] for row in cur.fetchall()]
        cur.execute("SELECT MIN(sale_date), MAX(sale_date) FROM public.retail_sales WHERE dataset_id = %s", (dataset_id,))
        minimum, maximum = cur.fetchone()
    return {
        "categories": categories,
        "min_date": minimum.isoformat() if minimum else None,
        "max_date": maximum.isoformat() if maximum else None,
    }


DATASET_COLUMNS = "id, name, filename, is_synthetic, total_rows, valid_rows, duplicates_removed, invalid_rows, created_at"


def _dataset(row: tuple[Any, ...]) -> dict[str, Any]:
    return {
        "id": str(row[0]), "name": row[1], "filename": row[2], "is_synthetic": row[3],
        "total_rows": row[4], "valid_rows": row[5], "duplicates_removed": row[6],
        "invalid_rows": row[7], "created_at": row[8].isoformat(),
    }


def fetch_datasets(conn: psycopg.Connection[Any]) -> list[dict[str, Any]]:
    with conn.cursor() as cur:
        cur.execute(f"SELECT {DATASET_COLUMNS} FROM public.datasets ORDER BY is_synthetic DESC, created_at DESC")
        return [_dataset(row) for row in cur.fetchall()]


def fetch_dataset(conn: psycopg.Connection[Any], dataset_id: UUID) -> dict[str, Any] | None:
    with conn.cursor() as cur:
        cur.execute(f"SELECT {DATASET_COLUMNS} FROM public.datasets WHERE id = %s", (dataset_id,))
        row = cur.fetchone()
    return _dataset(row) if row else None


def insert_dataset(conn: psycopg.Connection[Any], dataset_id: UUID, filename: str, summary: dict[str, Any]) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """INSERT INTO public.datasets
               (id, name, filename, is_synthetic, total_rows, valid_rows, duplicates_removed, invalid_rows)
               VALUES (%s, %s, %s, false, %s, %s, %s, %s)""",
            (dataset_id, filename.removesuffix(".csv")[:100], filename, summary["total_rows"],
             summary["valid_rows"], summary["duplicates_removed"], summary["invalid_rows"]),
        )
        cur.executemany(
            """INSERT INTO public.retail_sales
               (dataset_id, receipt_id, sale_date, product_name, category, quantity, unit_price)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            [(dataset_id, row["receipt_id"], row["sale_date"], row["product_name"], row["category"],
              row["quantity"], row["unit_price"]) for row in summary["records"]],
        )


def fetch_dashboard(conn: psycopg.Connection[Any], filters: dict[str, Any]) -> dict[str, Any]:
    where, params = where_clause(filters)
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT COALESCE(SUM(quantity * unit_price), 0),
                   COUNT(*),
                   COALESCE(SUM(quantity), 0),
                   COALESCE(SUM(quantity * unit_price) / NULLIF(COUNT(*), 0), 0)
            FROM public.retail_sales{where}
            """,
            params,
        )
        revenue, orders, units, average_order_value = cur.fetchone()

        cur.execute(
            f"""
            SELECT TO_CHAR(date_trunc('month', sale_date), 'YYYY-MM') AS month,
                   SUM(quantity * unit_price) AS revenue
            FROM public.retail_sales{where}
            GROUP BY date_trunc('month', sale_date)
            ORDER BY date_trunc('month', sale_date)
            """,
            params,
        )
        monthly = [{"month": row[0], "revenue": money(row[1])} for row in cur.fetchall()]

        cur.execute(
            f"""
            SELECT category, SUM(quantity * unit_price) AS revenue
            FROM public.retail_sales{where}
            GROUP BY category
            ORDER BY revenue DESC, category ASC
            """,
            params,
        )
        category = [{"category": row[0], "revenue": money(row[1])} for row in cur.fetchall()]

        cur.execute(
            f"""
            SELECT product_name, SUM(quantity * unit_price) AS revenue
            FROM public.retail_sales{where}
            GROUP BY product_name
            ORDER BY revenue DESC, product_name ASC
            LIMIT 5
            """,
            params,
        )
        products = [{"product_name": row[0], "revenue": money(row[1])} for row in cur.fetchall()]

        cur.execute(
            f"""
            SELECT receipt_id, sale_date, product_name, category, quantity, unit_price,
                   quantity * unit_price AS revenue
            FROM public.retail_sales{where}
            ORDER BY sale_date DESC, id DESC
            LIMIT 20
            """,
            params,
        )
        recent = [
            {
                "receipt_id": row[0],
                "sale_date": row[1].isoformat(),
                "product_name": row[2],
                "category": row[3],
                "quantity": int(row[4]),
                "unit_price": money(row[5]),
                "revenue": money(row[6]),
            }
            for row in cur.fetchall()
        ]

    return {
        "kpis": {
            "revenue": money(revenue),
            "orders": int(orders or 0),
            "units": int(units or 0),
            "average_order_value": money(average_order_value),
        },
        "monthly_revenue": monthly,
        "category_revenue": category,
        "top_products": products,
        "recent_sales": recent,
    }

