import time
from werkzeug.security import generate_password_hash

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
