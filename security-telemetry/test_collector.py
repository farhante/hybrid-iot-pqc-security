import pytest
from collector import create_app, evaluate_event


@pytest.mark.parametrize("event_type,rule_id,severity", [
    ("replay_or_duplicate_detected", "DET-MQTT-001", "HIGH"),
    ("telemetry_rejected", "DET-MMS-001", "MEDIUM"),
    ("api_authentication_failed", "DET-API-001", "MEDIUM"),
])
def test_detection_rules(event_type, rule_id, severity):
    result = evaluate_event(event_type)
    assert result["rule_id"] == rule_id
    assert result["severity"] == severity


def test_normal_telemetry_has_no_detection():
    assert evaluate_event("telemetry_accepted") is None


def test_collector_requires_bearer_token(tmp_path):
    app = create_app({
        "TESTING": True,
        "EVENT_TOKEN": "test-token-long-enough",
        "DB_PATH": str(tmp_path / "events.db"),
    })
    client = app.test_client()
    body = {"source": "mms", "event_type": "replay_or_duplicate_detected", "details": {"meter_id": "METER-001"}}
    assert client.post("/events", json=body).status_code == 401
    response = client.post("/events", json=body, headers={"Authorization": "Bearer test-token-long-enough"})
    assert response.status_code == 202
    assert response.json["detection"]["severity"] == "HIGH"


def test_invalid_source_and_event_rejected(tmp_path):
    app = create_app({"TESTING": True, "EVENT_TOKEN": "test-token", "DB_PATH": str(tmp_path / "events.db")})
    client = app.test_client()
    headers = {"Authorization": "Bearer test-token"}
    assert client.post("/events", json={"source": "bad", "event_type": "telemetry_accepted"}, headers=headers).status_code == 400
    assert client.post("/events", json={"source": "mms", "event_type": "unknown"}, headers=headers).status_code == 400
