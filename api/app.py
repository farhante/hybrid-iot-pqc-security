"""MMS read-only REST API with password-hash login and short-lived JWT auth."""
import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from flask import Flask, jsonify, request
from werkzeug.security import check_password_hash

ALLOWED_METERS = {"METER-001", "METER-002", "METER-003"}


def emit_security_event(event_type: str, details: dict, endpoint: str, token: str) -> bool:
    """Send selected API detections to the private collector; do not include passwords/tokens."""
    if event_type not in {"api_authentication_failed", "api_unauthorized"}:
        return False
    if not endpoint or len(token) < 32:
        return False
    safe_details = {}
    for key in ("username", "path", "remote_addr"):
        value = details.get(key)
        if isinstance(value, str):
            safe_details[key] = value[:128]
    payload = json.dumps(
        {"source": "api", "event_type": event_type, "details": safe_details},
        separators=(",", ":"),
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=2) as response:
            return response.status == 202
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=4096,
        JWT_SECRET=os.getenv("API_JWT_SECRET", ""),
        ADMIN_USERNAME=os.getenv("ADMIN_USERNAME", "lab_admin"),
        ADMIN_PASSWORD_HASH=os.getenv("ADMIN_PASSWORD_HASH", ""),
        DB_PATH=os.getenv("MMS_DB_PATH", "/data/telemetry.db"),
        SECURITY_EVENT_URL=os.getenv("SECURITY_EVENT_URL", ""),
        SECURITY_EVENT_TOKEN=os.getenv("SECURITY_EVENT_TOKEN", ""),
        JWT_ISSUER="abc-smart-energy-lab",
        JWT_AUDIENCE="abc-mms-api",
        JWT_TTL_SECONDS=600,
    )
    if test_config:
        app.config.update(test_config)

    if not app.config["TESTING"] and (
        len(app.config["JWT_SECRET"]) < 32 or not app.config["ADMIN_PASSWORD_HASH"]
    ):
        raise RuntimeError("Set API_JWT_SECRET (32+ chars) and ADMIN_PASSWORD_HASH in local .env")

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        return response

    def verify_bearer():
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            emit_security_event("api_unauthorized", {"path": request.path, "remote_addr": request.remote_addr},
                               app.config["SECURITY_EVENT_URL"], app.config["SECURITY_EVENT_TOKEN"])
            return None
        token = auth[7:].strip()
        try:
            claims = jwt.decode(
                token,
                app.config["JWT_SECRET"],
                algorithms=["HS256"],
                issuer=app.config["JWT_ISSUER"],
                audience=app.config["JWT_AUDIENCE"],
                options={"require": ["exp", "iat", "sub", "iss", "aud"]},
            )
            if claims.get("role") != "reader":
                emit_security_event("api_unauthorized", {"path": request.path, "remote_addr": request.remote_addr},
                                   app.config["SECURITY_EVENT_URL"], app.config["SECURITY_EVENT_TOKEN"])
                return None
            return claims
        except jwt.InvalidTokenError:
            emit_security_event("api_unauthorized", {"path": request.path, "remote_addr": request.remote_addr},
                               app.config["SECURITY_EVENT_URL"], app.config["SECURITY_EVENT_TOKEN"])
            return None

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "mms-api"})

    @app.post("/auth/token")
    def issue_token():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify({"error": "invalid_request"}), 400
        username = body.get("username")
        password = body.get("password")
        if (
            not isinstance(username, str)
            or not isinstance(password, str)
            or username != app.config["ADMIN_USERNAME"]
            or not check_password_hash(app.config["ADMIN_PASSWORD_HASH"], password)
        ):
            emit_security_event(
                "api_authentication_failed",
                {"username": username if isinstance(username, str) else "", "remote_addr": request.remote_addr},
                app.config["SECURITY_EVENT_URL"], app.config["SECURITY_EVENT_TOKEN"],
            )
            return jsonify({"error": "invalid_credentials"}), 401
        now = datetime.now(timezone.utc)
        token = jwt.encode(
            {
                "sub": username,
                "role": "reader",
                "iat": now,
                "exp": now + timedelta(seconds=app.config["JWT_TTL_SECONDS"]),
                "iss": app.config["JWT_ISSUER"],
                "aud": app.config["JWT_AUDIENCE"],
            },
            app.config["JWT_SECRET"],
            algorithm="HS256",
        )
        return jsonify({"access_token": token, "token_type": "Bearer",
                        "expires_in": app.config["JWT_TTL_SECONDS"]})

    @app.get("/api/v1/telemetry")
    def telemetry():
        claims = verify_bearer()
        if claims is None:
            return jsonify({"error": "unauthorized"}), 401
        meter_id = request.args.get("meter_id")
        if meter_id and meter_id not in ALLOWED_METERS:
            return jsonify({"error": "invalid_meter_id"}), 400
        try:
            limit = int(request.args.get("limit", "100"))
        except ValueError:
            return jsonify({"error": "invalid_limit"}), 400
        limit = max(1, min(limit, 500))
        query = (
            "SELECT meter_id, message_id, sequence, timestamp, active_power_kw, voltage_v, current_a, received_at "
            "FROM telemetry"
        )
        params = []
        if meter_id:
            query += " WHERE meter_id = ?"
            params.append(meter_id)
        query += " ORDER BY received_at DESC LIMIT ?"
        params.append(limit)
        db_path = Path(app.config["DB_PATH"])
        if not db_path.exists():
            return jsonify({"items": [], "count": 0})
        # Open SQLite strictly read-only; API container's shared data volume is mounted :ro.
        with sqlite3.connect(f"file:{db_path}?mode=ro", uri=True) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(query, params).fetchall()
        return jsonify({"items": [dict(row) for row in rows], "count": len(rows)})

    return app


if __name__ == "__main__":
    # Lab-only HTTP binding; host port is loopback-only in Compose.
    # Gunicorn serves the factory in the container; use TLS proxy before non-local exposure.
    create_app().run(host="0.0.0.0", port=5000, debug=False)
