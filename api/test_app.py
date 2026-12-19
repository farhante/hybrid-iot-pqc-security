import sqlite3
from werkzeug.security import generate_password_hash

import app as api_module
from app import create_app


def make_client(tmp_path):
    app = create_app({
        "TESTING": True,
        "JWT_SECRET": "test-only-secret-that-is-long-enough-123456",
        "ADMIN_USERNAME": "lab_admin",
        "ADMIN_PASSWORD_HASH": generate_password_hash("StrongLabPassword!123"),
        "DB_PATH": str(tmp_path / "telemetry.db"),
        "JWT_TTL_SECONDS": 600,
    })
    return app.test_client()


def token_for(client):
    response = client.post("/auth/token", json={
        "username": "lab_admin", "password": "StrongLabPassword!123"
    })
    assert response.status_code == 200
    return response.json["access_token"]


def test_token_issued_and_read_endpoint_requires_token(tmp_path):
    client = make_client(tmp_path)
    assert client.get("/api/v1/telemetry").status_code == 401
    token = token_for(client)
    response = client.get("/api/v1/telemetry", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json["count"] == 0


def test_api_reads_existing_telemetry_db_in_readonly_mode(tmp_path):
    db_path = tmp_path / "telemetry.db"
    with sqlite3.connect(db_path) as db:
        db.execute("""
          CREATE TABLE telemetry (
            meter_id TEXT, message_id TEXT, sequence INTEGER, timestamp TEXT,
            active_power_kw REAL, voltage_v REAL, current_a REAL, received_at TEXT
          )
        """)
        db.execute(
            "INSERT INTO telemetry VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("METER-001", "msg-1", 1, "2026-12-19T12:00:00+00:00", 2.1, 230.0, 9.0, "2026-12-19T12:00:01Z"),
        )
    client = create_app({
        "TESTING": True,
        "JWT_SECRET": "test-only-secret-that-is-long-enough-123456",
        "ADMIN_USERNAME": "lab_admin",
        "ADMIN_PASSWORD_HASH": generate_password_hash("StrongLabPassword!123"),
        "DB_PATH": str(db_path),
    }).test_client()
    token = token_for(client)
    response = client.get("/api/v1/telemetry?meter_id=METER-001",
                          headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json["count"] == 1
    assert response.json["items"][0]["message_id"] == "msg-1"


def test_invalid_password_rejected(tmp_path):
    client = make_client(tmp_path)
    response = client.post("/auth/token", json={"username": "lab_admin", "password": "wrong"})
    assert response.status_code == 401


def test_meter_filter_allowlist_and_limit_validation(tmp_path):
    client = make_client(tmp_path)
    token = token_for(client)
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/telemetry?meter_id=unknown", headers=headers).status_code == 400
    assert client.get("/api/v1/telemetry?limit=not-a-number", headers=headers).status_code == 400


def test_security_headers_present(tmp_path):
    client = make_client(tmp_path)
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"


def test_failed_login_emits_security_event(tmp_path, monkeypatch):
    emitted = []
    monkeypatch.setattr(
        api_module,
        "emit_security_event",
        lambda event_type, details, endpoint, token: emitted.append((event_type, details)) or True,
    )
    app = create_app({
        "TESTING": True,
        "JWT_SECRET": "test-only-secret-that-is-long-enough-123456",
        "ADMIN_USERNAME": "lab_admin",
        "ADMIN_PASSWORD_HASH": generate_password_hash("StrongLabPassword!123"),
        "DB_PATH": str(tmp_path / "telemetry.db"),
        "SECURITY_EVENT_URL": "http://collector.invalid/events",
        "SECURITY_EVENT_TOKEN": "test-event-token-long-enough",
    })
    response = app.test_client().post("/auth/token", json={"username": "lab_admin", "password": "bad"})
    assert response.status_code == 401
    assert emitted[0][0] == "api_authentication_failed"
    assert "password" not in emitted[0][1]
