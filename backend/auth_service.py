"""Server-side calls to Supabase Auth; tokens stay in HttpOnly cookies."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import request
import db


class AuthServiceError(Exception):
    pass


def auth_request(path: str, payload: dict, access_token: str | None = None):
    url = db.supabase_url()
    key = db.supabase_publishable_key()
    if not url.startswith("https://") or not key:
        raise AuthServiceError("Supabase Auth is not configured on the server.")
    headers = {"apikey": key, "Content-Type": "application/json"}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    req = Request(f"{url}/auth/v1/{path}", data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urlopen(req, timeout=8) as response:
            content = response.read()
            return json.loads(content) if content else {}
    except HTTPError as exc:
        try:
            body = json.load(exc)
            message = body.get("msg") or body.get("message") or body.get("error_description")
        except Exception:
            message = None
        raise AuthServiceError(message or "Supabase rejected the authentication request.") from exc
    except (URLError, TimeoutError) as exc:
        raise AuthServiceError("Supabase Auth is unavailable. Try again shortly.") from exc


def set_session_cookies(response, session: dict):
    secure = request.is_secure or os.getenv("COOKIE_SECURE") == "1"
    response.set_cookie("rl_access_token", session["access_token"], httponly=True, secure=secure,
                        samesite="Lax", path="/api", max_age=int(session.get("expires_in", 3600)))
    response.set_cookie("rl_refresh_token", session["refresh_token"], httponly=True, secure=secure,
                        samesite="Lax", path="/api", max_age=30 * 24 * 3600)
    return response


def clear_session_cookies(response):
    for name in ("rl_access_token", "rl_refresh_token"):
        response.delete_cookie(name, path="/api")
    return response
