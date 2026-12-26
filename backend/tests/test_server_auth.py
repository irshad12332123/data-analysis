from app import app
import db


def test_login_sets_httponly_cookies_without_returning_tokens(monkeypatch):
    monkeypatch.setattr("app.auth_request", lambda path, body: {
        "access_token": "access-secret", "refresh_token": "refresh-secret", "expires_in": 3600,
    })
    response = app.test_client().post("/api/auth/login", json={"email": "a@example.com", "password": "password"},
                                      headers={"X-Requested-With": "RetailLens"})
    assert response.status_code == 200
    assert response.get_json() == {"status": "signed_in"}
    cookies = response.headers.getlist("Set-Cookie")
    assert any("rl_access_token=" in item and "HttpOnly" in item for item in cookies)
    assert any("rl_refresh_token=" in item and "HttpOnly" in item for item in cookies)
    assert b"access-secret" not in response.data


def test_signup_confirmation_and_refresh(monkeypatch):
    calls = []
    def fake(path, body):
        calls.append(path)
        if path == "signup": return {"user": {"id": "test"}}
        return {"access_token": "new-access", "refresh_token": "new-refresh", "expires_in": 3600}
    monkeypatch.setattr("app.auth_request", fake)
    client = app.test_client()
    header = {"X-Requested-With": "RetailLens"}
    result = client.post("/api/auth/signup", json={"email": "a@example.com", "password": "password"}, headers=header)
    assert result.get_json()["status"] == "confirmation_required"
    client.set_cookie("rl_refresh_token", "old-refresh")
    result = client.post("/api/auth/refresh", headers=header)
    assert result.status_code == 200
    assert "token?grant_type=refresh_token" in calls


def test_mutating_request_needs_same_origin_header():
    response = app.test_client().post("/api/auth/login", json={"email": "a@example.com", "password": "password"})
    assert response.status_code == 403


def test_existing_backend_supabase_values_are_reused(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    monkeypatch.setenv("DATABASE_JWKS_URL", "https://example.supabase.co/auth/v1/.well-known/jwks.json")
    monkeypatch.setenv("DATABASE_PUBLISHABLE_KEY", "public-test-key")
    assert db.supabase_url() == "https://example.supabase.co"
    assert db.supabase_publishable_key() == "public-test-key"


def test_login_and_signup_trim_and_reject_blank_email(monkeypatch):
    seen = []
    monkeypatch.setattr("app.auth_request", lambda path, body: seen.append((path, body)) or {"user": {"id": "test"}})
    client = app.test_client()
    header = {"X-Requested-With": "RetailLens"}
    assert client.post("/api/auth/login", json={"email": "   ", "password": "password"}, headers=header).status_code == 400
    assert client.post("/api/auth/signup", json={"email": "   ", "password": "password"}, headers=header).status_code == 400
    client.post("/api/auth/signup", json={"email": "  a@example.com  ", "password": "password", "full_name": " A "}, headers=header)
    assert seen == [("signup", {"email": "a@example.com", "password": "password", "data": {"full_name": "A"}})]


def test_cors_preflight_and_cross_site_cookies(monkeypatch):
    monkeypatch.setenv("FRONTEND_ORIGIN", "https://retaillens.vercel.app")
    monkeypatch.setenv("COOKIE_SAMESITE", "None")
    monkeypatch.setattr("app.auth_request", lambda path, body: {
        "access_token": "a", "refresh_token": "r", "expires_in": 3600,
    })
    client = app.test_client()
    preflight = client.options("/api/auth/login", headers={"Origin": "https://retaillens.vercel.app"})
    assert preflight.status_code == 204
    assert preflight.headers.get("Access-Control-Allow-Origin") == "https://retaillens.vercel.app"
    assert preflight.headers.get("Access-Control-Allow-Credentials") == "true"

    login_res = client.post(
        "/api/auth/login",
        json={"email": "a@example.com", "password": "password"},
        headers={"Origin": "https://retaillens.vercel.app", "X-Requested-With": "RetailLens"},
    )
    assert login_res.status_code == 200
    assert login_res.headers.get("Access-Control-Allow-Origin") == "https://retaillens.vercel.app"
    cookies = login_res.headers.getlist("Set-Cookie")
    assert any("SameSite=None" in item and "Secure" in item for item in cookies)
