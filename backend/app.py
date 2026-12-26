"""RetailLens Flask API."""

from __future__ import annotations

import os
import psycopg
from io import BytesIO
from uuid import uuid4
from uuid import UUID

from flask import Flask, Response, g, jsonify, request, send_file
from markupsafe import escape

import db
from auth import require_auth, require_role
from auth_service import AuthServiceError, auth_request, clear_session_cookies, set_session_cookies
from analytics import parse_filters
from ingestion import MAX_FILE_BYTES, UploadValidationError, preprocess_csv
from insights import build_insights
from reports import build_report

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_BYTES + 1024 * 1024


def _allowed_origins() -> set[str]:
    raw = os.getenv("FRONTEND_ORIGIN", "")
    return {item.strip().rstrip("/") for item in raw.split(",") if item.strip()}


@app.before_request
def require_same_origin_header():
    if request.path.startswith("/api/"):
        if request.method == "OPTIONS":
            return Response(status=204)
        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            if request.headers.get("X-Requested-With") != "RetailLens":
                return jsonify({"error": "Missing same-origin request header."}), 403


@app.after_request
def add_cors_headers(response):
    if request.path.startswith("/api/"):
        origin = request.headers.get("Origin", "").rstrip("/")
        if origin and origin in _allowed_origins():
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Requested-With, Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, PUT, DELETE, OPTIONS"
            response.headers.add("Vary", "Origin")
    return response


@app.errorhandler(413)
def upload_too_large(_error):
    return jsonify({"error": "Upload is too large. CSV files must be 5 MB or smaller."}), 413


def error_response(message: str, status: int):
    return jsonify({"error": message}), status


def _prefers_html() -> bool:
    if request.headers.get("X-Requested-With") == "RetailLens":
        return False
    return request.accept_mimetypes.best_match(["application/json", "text/html"]) == "text/html"


def _error_page_response(status: int, title: str, message: str):
    if not _prefers_html():
        return error_response(message, status)
    safe_title = escape(title)
    safe_message = escape(message)
    safe_path = escape(request.path)
    html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{status} — {safe_title} | RetailLens</title>
    <style>
      body {{ margin: 0; font-family: Inter, system-ui, -apple-system, sans-serif; background: #0f172a; color: #f1f5f9; display: grid; place-items: center; min-height: 100vh; padding: 1.5rem; }}
      .card {{ max-width: 32rem; width: 100%; background: #1e293b; border: 1px solid #334155; border-radius: 1rem; padding: 2rem; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.25); }}
      .code {{ font-size: 0.75rem; font-weight: 700; letter-spacing: 0.16em; text-transform: uppercase; color: #5eead4; margin: 0; }}
      h1 {{ font-size: 1.5rem; margin: 0.5rem 0 0.75rem; }}
      p {{ color: #cbd5e1; font-size: 0.95rem; line-height: 1.6; margin: 0; }}
      code {{ background: #0f172a; padding: 0.15rem 0.4rem; border-radius: 0.375rem; color: #99f6e4; }}
      a {{ display: inline-block; margin-top: 1.5rem; background: #0f766e; color: #ffffff; text-decoration: none; font-weight: 600; font-size: 0.875rem; padding: 0.625rem 1rem; border-radius: 0.5rem; }}
      a:hover {{ background: #115e59; }}
    </style>
  </head>
  <body>
    <main class="card">
      <p class="code">Error {status}</p>
      <h1>{safe_title}</h1>
      <p>{safe_message} (<code>{safe_path}</code>)</p>
      <a href="/">Back to RetailLens</a>
    </main>
  </body>
</html>"""
    return Response(html, status=status, mimetype="text/html")


@app.errorhandler(404)
def not_found(_error):
    return _error_page_response(404, "Endpoint not found", "The requested API endpoint or route does not exist.")


@app.errorhandler(405)
def method_not_allowed(_error):
    return _error_page_response(405, "Method not allowed", "This HTTP method is not supported for the requested endpoint.")


@app.post("/api/auth/login")
def login():
    body = request.get_json(silent=True) or {}
    email, password = body.get("email"), body.get("password")
    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password:
        return error_response("Email and password are required.", 400)
    try:
        session = auth_request("token?grant_type=password", {"email": email.strip(), "password": password})
        return set_session_cookies(jsonify({"status": "signed_in"}), session)
    except AuthServiceError as exc:
        return error_response(str(exc), 400)


@app.post("/api/auth/signup")
def signup():
    body = request.get_json(silent=True) or {}
    email, password, name = body.get("email"), body.get("password"), body.get("full_name", "")
    if not isinstance(email, str) or not isinstance(password, str) or not isinstance(name, str) or not email.strip() or len(password) < 6:
        return error_response("Provide an email and a password of at least 6 characters.", 400)
    try:
        result = auth_request("signup", {"email": email.strip(), "password": password, "data": {"full_name": name.strip()}})
        response = jsonify({"status": "signed_in" if result.get("access_token") else "confirmation_required"})
        return set_session_cookies(response, result) if result.get("access_token") else response
    except AuthServiceError as exc:
        return error_response(str(exc), 400)


@app.post("/api/auth/refresh")
def refresh_session():
    token = request.cookies.get("rl_refresh_token")
    if not token:
        return error_response("Session expired. Please sign in again.", 401)
    try:
        session = auth_request("token?grant_type=refresh_token", {"refresh_token": token})
        return set_session_cookies(jsonify({"status": "refreshed"}), session)
    except AuthServiceError:
        response, status = error_response("Session expired. Please sign in again.", 401)
        return clear_session_cookies(response), status


@app.post("/api/auth/logout")
def logout():
    token = request.cookies.get("rl_access_token")
    if token:
        try:
            auth_request("logout", {}, token)
        except AuthServiceError:
            pass
    return clear_session_cookies(jsonify({"status": "signed_out"}))


def analysis_for_dataset(conn, selected_filters):
    dataset = db.fetch_dataset(conn, selected_filters["dataset_id"])
    if dataset is None:
        return None
    dashboard_data = db.fetch_dashboard(conn, selected_filters)
    bounds = db.fetch_filters(conn, selected_filters["dataset_id"])
    dashboard_data["insights"] = build_insights(dashboard_data, bounds, selected_filters)
    return dataset, dashboard_data, bounds


@app.get("/api/health")
def health():
    try:
        with db.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return jsonify({"status": "ok", "database": "ok"})
    except Exception:
        return error_response("Database unavailable. Check that DATABASE_URL in backend/.env is a PostgreSQL connection URI and the database is reachable.", 503)


@app.get("/api/filters")
@require_auth
def filters():
    try:
        selected = parse_filters(request.args)
    except ValueError as exc:
        return error_response(str(exc), 400)
    try:
        with db.get_connection() as conn:
            if db.fetch_dataset(conn, selected["dataset_id"]) is None:
                return error_response("Dataset not found.", 404)
            return jsonify(db.fetch_filters(conn, selected["dataset_id"]))
    except Exception:
        return error_response("Unable to load filter options from the database.", 503)


@app.get("/api/dashboard")
@require_auth
def dashboard():
    try:
        selected_filters = parse_filters(request.args)
    except ValueError as exc:
        return error_response(str(exc), 400)

    try:
        with db.get_connection() as conn:
            analysis = analysis_for_dataset(conn, selected_filters)
            if analysis is None:
                return error_response("Dataset not found.", 404)
            return jsonify(analysis[1])
    except (psycopg.Error, RuntimeError):
        return error_response("Unable to load dashboard data from the database.", 503)
    except Exception:
        return error_response("Unable to load dashboard data.", 500)


@app.get("/api/datasets")
@require_auth
def datasets():
    try:
        with db.get_connection() as conn:
            return jsonify({"datasets": db.fetch_datasets(conn)})
    except Exception:
        return error_response("Unable to load datasets.", 503)


@app.post("/api/datasets/upload")
@require_auth
@require_role("analyst", "admin")
def upload_dataset():
    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return error_response("Choose a CSV file to upload.", 400)
    filename = uploaded.filename.replace("\\", "/").split("/")[-1][:255]
    try:
        summary = preprocess_csv(uploaded.stream.read(MAX_FILE_BYTES + 1), filename)
    except UploadValidationError as exc:
        return jsonify({"error": str(exc), "issues": exc.issues}), 422
    dataset_id = uuid4()
    try:
        with db.get_connection() as conn:
            db.insert_dataset(conn, dataset_id, filename, summary)
    except Exception:
        return error_response("Unable to save the dataset. No records were inserted.", 503)
    return jsonify({
        "dataset_id": str(dataset_id), "filename": filename,
        "total_rows": summary["total_rows"], "valid_rows": summary["valid_rows"],
        "duplicates_removed": summary["duplicates_removed"], "invalid_rows": summary["invalid_rows"],
        "issues": summary["issues"], "status": "completed",
    }), 201


@app.get("/api/reports/pdf")
@require_auth
def pdf_report():
    try:
        selected = parse_filters(request.args)
    except ValueError as exc:
        return error_response(str(exc), 400)
    try:
        with db.get_connection() as conn:
            analysis = analysis_for_dataset(conn, selected)
            if analysis is None:
                return error_response("Dataset not found.", 404)
            dataset, dashboard_data, bounds = analysis
            report = build_report(dataset, selected, bounds, dashboard_data)
    except Exception:
        return error_response("Unable to generate the report.", 503)
    first = selected["start_date"] or bounds["min_date"] or "all"
    last = selected["end_date"] or bounds["max_date"] or "all"
    return send_file(BytesIO(report), mimetype="application/pdf", as_attachment=True,
                     download_name=f"RetailLens_Sales_Report_{first}_{last}.pdf")


@app.get("/api/me")
@require_auth
def me():
    return jsonify(g.current_user)


@app.get("/api/admin/users")
@require_auth
@require_role("admin")
def admin_users():
    try:
        with db.get_connection() as conn:
            return jsonify({"users": db.list_user_profiles(conn)})
    except Exception:
        return error_response("Unable to load user profiles.", 503)


@app.patch("/api/admin/users/<user_id>/role")
@require_auth
@require_role("admin")
def admin_update_role(user_id):
    try:
        target_id = UUID(user_id)
    except ValueError:
        return error_response("Invalid user ID.", 400)
    body = request.get_json(silent=True)
    role = body.get("role") if isinstance(body, dict) else None
    if not isinstance(role, str) or role not in db.ROLES:
        return error_response("Role must be viewer, analyst, or admin.", 400)
    if target_id == UUID(g.current_user["id"]) and role != "admin":
        return error_response("You cannot demote your own admin account.", 400)
    try:
        with db.get_connection() as conn:
            updated = db.update_user_role(conn, user_id, role)
    except Exception:
        return error_response("Unable to update user role.", 503)
    return jsonify(updated) if updated else error_response("User not found.", 404)


if __name__ == "__main__":
    app.run(debug=False)

