from contextlib import nullcontext
from datetime import date
from io import BytesIO

from pypdf import PdfReader

import db
import auth
from analytics import aggregate_rows
from app import app


DATASET_ID = "00000000-0000-0000-0000-000000000001"
ROWS = [
    {"id": 1, "receipt_id": "R1", "sale_date": date(2026, 1, 1), "product_name": "Rice", "category": "Grocery", "quantity": 2, "unit_price": "100.00"},
    {"id": 2, "receipt_id": "R2", "sale_date": date(2026, 2, 1), "product_name": "Shirt", "category": "Clothing", "quantity": 1, "unit_price": "500.00"},
]


def test_report_metrics_match_filtered_dashboard(monkeypatch):
    monkeypatch.setattr(auth, "verify_supabase_token", lambda token: {"sub": DATASET_ID, "email": "a@example.com"})
    monkeypatch.setattr(db, "ensure_user_profile", lambda *args: {"id": DATASET_ID, "role": "viewer"})
    received_filters = []
    monkeypatch.setattr(db, "get_connection", lambda: nullcontext(object()))
    monkeypatch.setattr(db, "fetch_dataset", lambda conn, dataset_id: {
        "id": str(dataset_id), "name": "Test upload", "is_synthetic": False,
        "total_rows": 2, "valid_rows": 2, "duplicates_removed": 0, "invalid_rows": 0,
    })
    monkeypatch.setattr(db, "fetch_filters", lambda conn, dataset_id: {
        "categories": ["Clothing", "Grocery"], "min_date": "2026-01-01", "max_date": "2026-02-28",
    })

    def dashboard(conn, filters):
        received_filters.append(filters.copy())
        return aggregate_rows([row for row in ROWS if row["category"] == filters["category"]])

    monkeypatch.setattr(db, "fetch_dashboard", dashboard)
    client = app.test_client()
    query = f"?dataset_id={DATASET_ID}&start_date=2026-01-01&end_date=2026-02-28&category=Grocery"
    headers = {"Authorization": "Bearer test"}
    dashboard_response = client.get("/api/dashboard" + query, headers=headers)
    report_response = client.get("/api/reports/pdf" + query, headers=headers)
    assert dashboard_response.status_code == 200
    assert report_response.status_code == 200
    assert report_response.data.startswith(b"%PDF")
    assert received_filters[0] == received_filters[1]
    text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(report_response.data)).pages)
    kpis = dashboard_response.get_json()["kpis"]
    assert f"INR {kpis['revenue']:,.2f}" in text
    assert f"INR {kpis['average_order_value']:,.2f}" in text
    assert "Processed sales records in this report: 1" in text
    assert "Category: Grocery" in text
    assert "Shirt" not in text


def test_report_rejects_invalid_dates_before_database(monkeypatch):
    monkeypatch.setattr(auth, "verify_supabase_token", lambda token: {"sub": DATASET_ID, "email": "a@example.com"})
    monkeypatch.setattr(db, "get_connection", lambda: nullcontext(object()))
    monkeypatch.setattr(db, "ensure_user_profile", lambda *args: {"id": DATASET_ID, "role": "viewer"})
    response = app.test_client().get("/api/reports/pdf?start_date=2026-03-01&end_date=2026-02-01", headers={"Authorization": "Bearer test"})
    assert response.status_code == 400
