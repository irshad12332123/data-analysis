from contextlib import nullcontext
from io import BytesIO

import pytest

import auth
import db
from app import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(auth, "verify_supabase_token", lambda token: {"sub": "00000000-0000-0000-0000-000000000001", "email": "a@example.com"})
    monkeypatch.setattr(db, "ensure_user_profile", lambda *args: {"id": "00000000-0000-0000-0000-000000000001", "role": "analyst"})
    monkeypatch.setattr(db, "get_connection", lambda: nullcontext(object()))
    monkeypatch.setattr(db, "fetch_dataset", lambda conn, dataset_id: {"id": str(dataset_id)})
    return app.test_client()


def test_upload_summary_and_insert(client, monkeypatch):
    inserted = []
    monkeypatch.setattr(db, "insert_dataset", lambda conn, dataset_id, filename, summary: inserted.append((dataset_id, summary)))
    csv = b"receipt_id,sale_date,product_name,category,quantity,unit_price\nR1,2026-01-01,Rice,Grocery,2,100\nR1,2026-01-01,Rice,Grocery,2,100\nR2,2026-01-02,Oil,Grocery,-1,200\n"
    response = client.post("/api/datasets/upload", data={"file": (BytesIO(csv), "sales.csv")}, headers={"Authorization": "Bearer test", "X-Requested-With": "RetailLens"})
    assert response.status_code == 201
    assert response.get_json()["valid_rows"] == 1
    assert response.get_json()["duplicates_removed"] == 1
    assert response.get_json()["invalid_rows"] == 1
    assert len(inserted) == 1


def test_invalid_upload_never_inserts(client, monkeypatch):
    inserted = []
    monkeypatch.setattr(db, "insert_dataset", lambda *args: inserted.append(True))
    csv = b"receipt_id,sale_date,product_name,category,quantity,unit_price\nR1,2026-01-01,Rice,Grocery,1,100\nR1,2026-01-01,Rice,Grocery,2,100\n"
    response = client.post("/api/datasets/upload", data={"file": (BytesIO(csv), "sales.csv")}, headers={"Authorization": "Bearer test", "X-Requested-With": "RetailLens"})
    assert response.status_code == 422
    assert "Conflicting" in response.get_json()["error"]
    assert not inserted


def test_invalid_dataset_id_returns_400(client):
    response = client.get("/api/dashboard?dataset_id=nope", headers={"Authorization": "Bearer test"})
    assert response.status_code == 400
