"""Deterministic insight text derived from dashboard aggregates."""

from __future__ import annotations

import calendar
from datetime import date
from typing import Any

from analytics import money


def _complete_month(month: str, first: date, last: date) -> bool:
    year, month_number = map(int, month.split("-"))
    return first <= date(year, month_number, 1) and last >= date(
        year, month_number, calendar.monthrange(year, month_number)[1]
    )


def build_insights(dashboard: dict[str, Any], dataset_bounds: dict[str, Any], filters: dict[str, Any]) -> dict[str, Any]:
    kpis = dashboard["kpis"]
    if kpis["orders"] == 0:
        return {"items": ["No sales match the selected filters."], "monthly_growth_pct": None}

    items: list[str] = []
    revenue = kpis["revenue"]
    categories = dashboard["category_revenue"]
    products = dashboard["top_products"]
    if categories:
        leader = categories[0]
        items.append(f"{leader['category']} generated the highest category revenue (INR {leader['revenue']:,.2f}).")
        if revenue > 0:
            for category in categories[:10]:
                share = category["revenue"] / revenue * 100
                items.append(f"{category['category']} contributed {share:.1f}% of selected revenue.")
            if len(categories) > 10:
                remainder = sum(row["revenue"] for row in categories[10:]) / revenue * 100
                items.append(f"The remaining {len(categories) - 10} categories contributed {remainder:.1f}% combined.")
    if products:
        leader = products[0]
        items.append(f"{leader['product_name']} was the top product by revenue (INR {leader['revenue']:,.2f}).")
    items.append(f"Average order value was INR {kpis['average_order_value']:,.2f} across {kpis['orders']:,} receipts.")

    first_value = dataset_bounds.get("min_date")
    last_value = dataset_bounds.get("max_date")
    growth: float | None = None
    if first_value and last_value:
        first = max(date.fromisoformat(first_value), filters.get("start_date") or date.min)
        last = min(date.fromisoformat(last_value), filters.get("end_date") or date.max)
        complete = [row for row in dashboard["monthly_revenue"] if _complete_month(row["month"], first, last)]
        if complete:
            best = max(complete, key=lambda row: (row["revenue"], row["month"]))
            low = min(complete, key=lambda row: (row["revenue"], row["month"]))
            items.append(f"{best['month']} had the highest observed complete-month revenue (INR {best['revenue']:,.2f}).")
            items.append(f"{low['month']} had the lowest observed complete-month revenue (INR {low['revenue']:,.2f}).")
        if len(complete) >= 2:
            previous, current = complete[-2:]
            previous_year, previous_month = map(int, previous["month"].split("-"))
            current_year, current_month = map(int, current["month"].split("-"))
            adjacent = current_year * 12 + current_month - (previous_year * 12 + previous_month) == 1
            if adjacent and previous["revenue"] > 0:
                growth = money((current["revenue"] - previous["revenue"]) / previous["revenue"] * 100)
                direction = "increased" if growth >= 0 else "decreased"
                items.append(f"Revenue {direction} by {abs(growth):.1f}% from {previous['month']} to {current['month']} (complete months).")
    if growth is None:
        items.append("Month-over-month growth needs two consecutive complete months with non-zero prior revenue.")
    return {"items": items, "monthly_growth_pct": growth}
