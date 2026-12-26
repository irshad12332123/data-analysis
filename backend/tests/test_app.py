from contextlib import nullcontext

import auth
import db
from app import app


def test_invalid_dashboard_dates_return_400_without_database(monkeypatch):
    monkeypatch.setattr(auth, "verify_supabase_token", lambda token: {"sub": "00000000-0000-0000-0000-000000000001", "email": "a@example.com"})
    monkeypatch.setattr(db, "get_connection", lambda: nullcontext(object()))
    monkeypatch.setattr(db, "ensure_user_profile", lambda *args: {"id": "00000000-0000-0000-0000-000000000001", "role": "viewer"})
    client = app.test_client()
    response = client.get("/api/dashboard?start_date=2026-03-01&end_date=2026-02-01", headers={"Authorization": "Bearer test"})
    assert response.status_code == 400
    assert response.get_json() == {"error": "start_date cannot be after end_date"}


def test_missing_database_is_a_clear_health_failure(monkeypatch):
    def fail_connection():
        raise RuntimeError("missing")

    monkeypatch.setattr("db.get_connection", fail_connection)
    response = app.test_client().get("/api/health")
    assert response.status_code == 503
    assert "Database unavailable" in response.get_json()["error"]


def test_https_database_url_is_rejected_without_exposing_it(monkeypatch):
    import pytest
    import db

    monkeypatch.setenv("DATABASE_URL", "https://example.database.co")
    with pytest.raises(RuntimeError, match="PostgreSQL connection URI"):
        db.get_connection()


def test_nonexistent_api_returns_json_404_for_api_clients():
    client = app.test_client()
    response = client.get("/api/does-not-exist", headers={"Accept": "application/json"})
    assert response.status_code == 404
    assert response.get_json() == {"error": "The requested API endpoint or route does not exist."}


def test_nonexistent_route_returns_escaped_error_page_for_browsers():
    client = app.test_client()
    response = client.get(
        "/api/<script>alert(1)</script>",
        headers={"Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"},
    )
    assert response.status_code == 404
    assert response.mimetype == "text/html"
    assert b"Error 404" in response.data
    assert b"<script>" not in response.data
    assert b"&lt;script&gt;" in response.data

