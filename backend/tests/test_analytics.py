from datetime import date
from decimal import Decimal
from uuid import UUID

import pytest

from analytics import aggregate_rows, parse_filters
from db import fetch_dashboard, fetch_filters, where_clause


FIXTURE = [
    {"id": 1, "receipt_id": "T-1", "sale_date": date(2026, 1, 10), "category": "Electronics", "product_name": "Cable", "quantity": 2, "unit_price": "100.00"},
    {"id": 2, "receipt_id": "T-2", "sale_date": date(2026, 1, 20), "category": "Electronics", "product_name": "Charger", "quantity": 1, "unit_price": "500.00"},
    {"id": 3, "receipt_id": "T-3", "sale_date": date(2026, 2, 5), "category": "Grocery", "product_name": "Rice", "quantity": 3, "unit_price": "80.00"},
    {"id": 4, "receipt_id": "T-4", "sale_date": date(2026, 2, 10), "category": "Grocery", "product_name": "Oil", "quantity": 2, "unit_price": "150.00"},
    {"id": 5, "receipt_id": "T-5", "sale_date": date(2026, 3, 1), "category": "Electronics", "product_name": "Cable", "quantity": 1, "unit_price": "100.00"},
]


def test_fixture_metrics_and_sorted_views():
    result = aggregate_rows(FIXTURE)
    assert result["kpis"] == {"revenue": 1340.0, "orders": 5, "units": 9, "average_order_value": 268.0}
    assert result["monthly_revenue"] == [
        {"month": "2026-01", "revenue": 700.0},
        {"month": "2026-02", "revenue": 540.0},
        {"month": "2026-03", "revenue": 100.0},
    ]
    assert result["category_revenue"] == [
        {"category": "Electronics", "revenue": 800.0},
        {"category": "Grocery", "revenue": 540.0},
    ]
    assert result["top_products"][0] == {"product_name": "Charger", "revenue": 500.0}
    assert len(result["recent_sales"]) == 5
    assert result["recent_sales"][0]["receipt_id"] == "T-5"


def test_empty_result_is_explicit():
    result = aggregate_rows([])
    assert result["kpis"] == {"revenue": 0.0, "orders": 0, "units": 0, "average_order_value": 0.0}
    assert result["monthly_revenue"] == []
    assert result["recent_sales"] == []


def test_strict_filter_validation():
    parsed = parse_filters({"start_date": "2026-02-01", "end_date": "2026-02-28", "category": "Grocery"})
    assert parsed["start_date"] == date(2026, 2, 1)
    assert parsed["category"] == "Grocery"
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        parse_filters({"start_date": "02/01/2026"})
    with pytest.raises(ValueError, match="after"):
        parse_filters({"start_date": "2026-03-01", "end_date": "2026-02-01"})
    with pytest.raises(ValueError, match="valid date"):
        parse_filters({"end_date": "2026-02-31"})


def test_dataset_filter_is_always_bound():
    selected = parse_filters({"dataset_id": "00000000-0000-0000-0000-000000000002", "category": "Grocery"})
    clause, params = where_clause(selected)
    assert clause.startswith(" WHERE dataset_id = %s")
    assert len(params) == 2
    assert str(params[0]) == "00000000-0000-0000-0000-000000000002"


def test_every_analytics_query_is_scoped_to_selected_dataset():
    calls = []

    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def execute(self, sql, params): calls.append((sql, params))
        def fetchone(self):
            return (None, None) if "MIN(sale_date)" in calls[-1][0] else (Decimal(0), 0, 0, Decimal(0))
        def fetchall(self): return []

    class Connection:
        def cursor(self): return Cursor()

    selected_id = UUID("00000000-0000-0000-0000-000000000002")
    fetch_dashboard(Connection(), {"dataset_id": selected_id, "start_date": None, "end_date": None, "category": None})
    assert len(calls) == 5
    assert all("dataset_id = %s" in sql and params[0] == selected_id for sql, params in calls)
    calls.clear()
    fetch_filters(Connection(), selected_id)
    assert len(calls) == 2
    assert all("dataset_id = %s" in sql and params[0] == selected_id for sql, params in calls)

