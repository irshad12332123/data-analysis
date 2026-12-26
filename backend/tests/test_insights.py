from datetime import date

from insights import build_insights


def test_insights_use_actual_aggregates_and_complete_months():
    dashboard = {
        "kpis": {"revenue": 500.0, "orders": 5, "units": 10, "average_order_value": 100.0},
        "category_revenue": [{"category": "Grocery", "revenue": 300.0}, {"category": "Apparel", "revenue": 200.0}],
        "top_products": [{"product_name": "Rice", "revenue": 250.0}],
        "monthly_revenue": [{"month": "2026-01", "revenue": 100.0}, {"month": "2026-02", "revenue": 150.0}, {"month": "2026-03", "revenue": 200.0}, {"month": "2026-04", "revenue": 50.0}],
    }
    result = build_insights(dashboard, {"min_date": "2026-01-15", "max_date": "2026-04-10"}, {"start_date": None, "end_date": None})
    assert result["monthly_growth_pct"] == 33.33
    assert any("60.0%" in item for item in result["items"])
    assert any("2026-03 had the highest observed" in item for item in result["items"])
    assert not any("2026-04 had the lowest observed" in item for item in result["items"])


def test_partial_filter_disables_growth_and_zero_orders_are_safe():
    dashboard = {"kpis": {"revenue": 0, "orders": 0, "units": 0, "average_order_value": 0}, "category_revenue": [], "top_products": [], "monthly_revenue": []}
    assert build_insights(dashboard, {}, {})["monthly_growth_pct"] is None
    dashboard["kpis"] = {"revenue": 100, "orders": 1, "units": 1, "average_order_value": 100}
    dashboard["monthly_revenue"] = [{"month": "2026-02", "revenue": 100}]
    result = build_insights(dashboard, {"min_date": "2026-01-01", "max_date": "2026-03-31"}, {"start_date": date(2026, 2, 10), "end_date": date(2026, 2, 20)})
    assert result["monthly_growth_pct"] is None
