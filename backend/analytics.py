"""Small pure helpers used by the API and its deterministic fixture tests."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Iterable, Mapping
from uuid import UUID

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SAMPLE_DATASET_ID = UUID("00000000-0000-0000-0000-000000000001")


def parse_date(value: str | None, field_name: str) -> date | None:
    if value is None:
        return None
    if not ISO_DATE.fullmatch(value):
        raise ValueError(f"{field_name} must use YYYY-MM-DD format")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} is not a valid date") from exc


def parse_filters(args: Mapping[str, Any]) -> dict[str, Any]:
    dataset_value = args.get("dataset_id")
    if dataset_value == "":
        raise ValueError("dataset_id cannot be empty")
    try:
        dataset_id = UUID(dataset_value) if dataset_value else SAMPLE_DATASET_ID
    except (ValueError, TypeError) as exc:
        raise ValueError("dataset_id must be a valid UUID") from exc
    start_date = parse_date(args.get("start_date"), "start_date")
    end_date = parse_date(args.get("end_date"), "end_date")
    category = args.get("category")
    if category == "":
        raise ValueError("category cannot be empty")
    if start_date and end_date and start_date > end_date:
        raise ValueError("start_date cannot be after end_date")
    return {"dataset_id": dataset_id, "start_date": start_date, "end_date": end_date, "category": category}


def money(value: Decimal | int | float | None) -> float:
    amount = Decimal(value or 0).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(amount)


def empty_dashboard() -> dict[str, Any]:
    return {
        "kpis": {"revenue": 0.0, "orders": 0, "units": 0, "average_order_value": 0.0},
        "monthly_revenue": [],
        "category_revenue": [],
        "top_products": [],
        "recent_sales": [],
    }


def aggregate_rows(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Aggregate a small row fixture using the same business formulas as SQL.

    Production requests aggregate in PostgreSQL. This helper makes the metric
    contract independently testable without requiring a live Supabase project.
    """

    records = list(rows)
    if not records:
        return empty_dashboard()

    def revenue(row: Mapping[str, Any]) -> Decimal:
        return Decimal(str(row["quantity"])) * Decimal(str(row["unit_price"]))

    total_revenue = sum((revenue(row) for row in records), Decimal("0"))
    total_units = sum(int(row["quantity"]) for row in records)
    by_month: dict[str, Decimal] = {}
    by_category: dict[str, Decimal] = {}
    by_product: dict[str, Decimal] = {}
    for row in records:
        amount = revenue(row)
        month = row["sale_date"].isoformat()[:7]
        by_month[month] = by_month.get(month, Decimal("0")) + amount
        by_category[row["category"]] = by_category.get(row["category"], Decimal("0")) + amount
        by_product[row["product_name"]] = by_product.get(row["product_name"], Decimal("0")) + amount

    recent = sorted(records, key=lambda row: (row["sale_date"], row.get("id", 0)), reverse=True)[:20]
    return {
        "kpis": {
            "revenue": money(total_revenue),
            "orders": len(records),
            "units": total_units,
            "average_order_value": money(total_revenue / len(records)),
        },
        "monthly_revenue": [
            {"month": month, "revenue": money(amount)} for month, amount in sorted(by_month.items())
        ],
        "category_revenue": [
            {"category": category, "revenue": money(amount)}
            for category, amount in sorted(by_category.items(), key=lambda item: (-item[1], item[0]))
        ],
        "top_products": [
            {"product_name": product, "revenue": money(amount)}
            for product, amount in sorted(by_product.items(), key=lambda item: (-item[1], item[0]))[:5]
        ],
        "recent_sales": [
            {
                "receipt_id": row["receipt_id"],
                "sale_date": row["sale_date"].isoformat(),
                "product_name": row["product_name"],
                "category": row["category"],
                "quantity": int(row["quantity"]),
                "unit_price": money(row["unit_price"]),
                "revenue": money(revenue(row)),
            }
            for row in recent
        ],
    }

