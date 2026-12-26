"""Supabase JWT verification and Flask role checks."""
from __future__ import annotations

import os
from functools import lru_cache, wraps
from uuid import UUID

import jwt
from flask import g, jsonify, request

import db


@lru_cache(maxsize=4)
def _jwks(url: str):
    return jwt.PyJWKClient(url, cache_jwk_set=True, lifespan=300, timeout=10)


def verify_supabase_token(token: str):
    url = db.supabase_url()
    if not url.startswith("https://"):
        raise RuntimeError("SUPABASE_URL is not configured")
    issuer = f"{url}/auth/v1"
    algorithm = jwt.get_unverified_header(token).get("alg")
    if algorithm in {"ES256", "RS256"}:
        key = _jwks(f"{issuer}/.well-known/jwks.json").get_signing_key_from_jwt(token).key
    elif algorithm == "HS256" and os.getenv("SUPABASE_JWT_SECRET"):
        key = os.environ["SUPABASE_JWT_SECRET"]
    else:
        raise jwt.InvalidAlgorithmError("Unsupported algorithm")
    claims = jwt.decode(token, key, algorithms=[algorithm], audience="authenticated", issuer=issuer,
                        leeway=10, options={"require": ["exp", "aud", "iss", "sub"]})
    UUID(claims["sub"])
    if not isinstance(claims.get("email"), str) or not claims["email"]:
        raise jwt.InvalidTokenError("Missing email")
    return claims


def require_auth(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        parts = request.headers.get("Authorization", "").split()
        bearer = parts[1] if len(parts) == 2 and parts[0].lower() == "bearer" else None
        token = bearer or request.cookies.get("rl_access_token")
        if not token:
            return jsonify({"error": "Authentication required."}), 401
        try:
            claims = verify_supabase_token(token)
        except (RuntimeError, jwt.PyJWKClientConnectionError):
            return jsonify({"error": "Authentication service is temporarily unavailable."}), 503
        except (jwt.PyJWTError, ValueError, KeyError, TypeError):
            return jsonify({"error": "Invalid or expired session. Please sign in again."}), 401
        try:
            metadata = claims.get("user_metadata")
            full_name = metadata.get("full_name") if isinstance(metadata, dict) else None
            with db.get_connection() as conn:
                g.current_user = db.ensure_user_profile(conn, claims["sub"], claims["email"], full_name)
        except Exception:
            return jsonify({"error": "Unable to load your account profile."}), 503
        return view(*args, **kwargs)
    return wrapped


def require_role(*roles: str):
    def decorate(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.current_user["role"] not in roles:
                return jsonify({"error": "You do not have permission for this action."}), 403
            return view(*args, **kwargs)
        return wrapped
    return decorate
