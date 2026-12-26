from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from io import BytesIO

import jwt
import pytest

import db
from app import app

USER = "00000000-0000-0000-0000-000000000011"
OTHER = "00000000-0000-0000-0000-000000000012"
SECRET = "test-secret-at-least-32-bytes-long!!"


def headers(monkeypatch, *, audience="authenticated", expired=False, tampered=False):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_JWT_SECRET", SECRET)
    token = jwt.encode({
        "sub": USER, "email": "user@example.com", "aud": audience,
        "iss": "https://example.supabase.co/auth/v1",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=-1 if expired else 5),
    }, SECRET, algorithm="HS256")
    if tampered:
        token = token[:-2] + ("aa" if token[-2:] != "aa" else "bb")
    return {"Authorization": f"Bearer {token}", "X-Requested-With": "RetailLens"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(db, "get_connection", lambda: nullcontext(object()))
    monkeypatch.setattr(db, "fetch_dataset", lambda conn, dataset_id: {"id": str(dataset_id)})
    monkeypatch.setattr(db, "fetch_datasets", lambda conn: [])
    monkeypatch.setattr(db, "fetch_filters", lambda conn, dataset_id: {"categories": [], "min_date": None, "max_date": None})
    monkeypatch.setattr(db, "fetch_dashboard", lambda conn, filters: {
        "kpis": {"revenue": 0, "orders": 0, "units": 0, "average_order_value": 0},
        "monthly_revenue": [], "category_revenue": [], "top_products": [], "recent_sales": [],
    })
    return app.test_client()


@pytest.mark.parametrize("path", ["/api/filters", "/api/dashboard", "/api/datasets", "/api/datasets/upload", "/api/reports/pdf", "/api/me", "/api/admin/users"])
def test_protected_routes_reject_missing_token(client, path):
    response = client.post(path, headers={"X-Requested-With": "RetailLens"}) if path.endswith("/upload") else client.get(path)
    assert response.status_code == 401


@pytest.mark.parametrize("variant", ["expired", "tampered", "audience"])
def test_bad_tokens_are_rejected(client, monkeypatch, variant):
    options = {variant: True} if variant != "audience" else {"audience": "anon"}
    assert client.get("/api/me", headers=headers(monkeypatch, **options)).status_code == 401


@pytest.mark.parametrize("role", ["viewer", "analyst", "admin"])
def test_signed_users_can_read_analytics_and_reports(client, monkeypatch, role):
    monkeypatch.setattr(db, "ensure_user_profile", lambda *args: {"id": USER, "email": "user@example.com", "role": role})
    monkeypatch.setattr("app.build_report", lambda *args: b"%PDF-1.4\n")
    signed = headers(monkeypatch)
    assert client.get("/api/filters", headers=signed).status_code == 200
    assert client.get("/api/dashboard", headers=signed).status_code == 200
    assert client.get("/api/datasets", headers=signed).status_code == 200
    assert client.get("/api/reports/pdf", headers=signed).status_code == 200
    assert client.get("/api/me", headers=signed).get_json()["role"] == role


def test_viewer_cannot_upload_or_manage_users(client, monkeypatch):
    monkeypatch.setattr(db, "ensure_user_profile", lambda *args: {"id": USER, "role": "viewer"})
    signed = headers(monkeypatch)
    assert client.post("/api/datasets/upload", headers=signed).status_code == 403
    assert client.get("/api/admin/users", headers=signed).status_code == 403
    assert client.patch(f"/api/admin/users/{OTHER}/role", headers=signed, json={"role": "admin"}).status_code == 403


def test_analyst_can_upload_but_cannot_manage_roles(client, monkeypatch):
    monkeypatch.setattr(db, "ensure_user_profile", lambda *args: {"id": USER, "role": "analyst"})
    monkeypatch.setattr(db, "insert_dataset", lambda *args: None)
    signed = headers(monkeypatch)
    csv = b"receipt_id,sale_date,product_name,category,quantity,unit_price\nR1,2026-01-01,Rice,Grocery,2,100\n"
    assert client.post("/api/datasets/upload", headers=signed, data={"file": (BytesIO(csv), "sales.csv")}).status_code == 201
    assert client.get("/api/admin/users", headers=signed).status_code == 403


def test_admin_role_changes_and_self_demote_guard(client, monkeypatch):
    monkeypatch.setattr(db, "ensure_user_profile", lambda *args: {"id": USER, "role": "admin"})
    monkeypatch.setattr(db, "list_user_profiles", lambda conn: [{"id": USER, "role": "admin"}])
    monkeypatch.setattr(db, "update_user_role", lambda conn, user_id, role: {"id": user_id, "role": role})
    signed = headers(monkeypatch)
    assert client.get("/api/admin/users", headers=signed).status_code == 200
    assert client.patch(f"/api/admin/users/{OTHER}/role", headers=signed, json={"role": "analyst"}).get_json()["role"] == "analyst"
    assert client.patch(f"/api/admin/users/{USER}/role", headers=signed, json={"role": "viewer"}).status_code == 400
    assert client.patch(f"/api/admin/users/{OTHER}/role", headers=signed, json={"role": []}).status_code == 400


def test_bearer_header_overrides_stale_cookie(client, monkeypatch):
    monkeypatch.setattr(db, "ensure_user_profile", lambda *args: {"id": USER, "email": "user@example.com", "role": "viewer"})
    signed = headers(monkeypatch)
    client.set_cookie("rl_access_token", "stale.invalid.token")
    assert client.get("/api/me", headers=signed).status_code == 200
