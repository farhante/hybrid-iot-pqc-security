import json
from agent_service import create_app, deterministic_summary


def test_deterministic_summary_has_alert_context():
    alerts = [
        {"id": 8, "severity": "HIGH", "rule_id": "DET-ML-001", "event_type": "ml_anomaly_detected", "source": "agent"},
        {"id": 7, "severity": "MEDIUM", "rule_id": "DET-MMS-001", "event_type": "telemetry_rejected", "source": "mms"},
    ]
    result = deterministic_summary(alerts)
    assert "Alert records reviewed: 2" in result
    assert "HIGH=1" in result
    assert "DET-ML-001" in result


def test_investigation_requires_agent_token(monkeypatch):
    app = create_app({
        "TESTING": True,
        "AGENT_SERVICE_TOKEN": "agent-test-token",
        "COLLECTOR_TOKEN": "collector-test-token",
        "ALERTS_URL": "http://collector.invalid/alerts",
        "LOCAL_LLM_URL": "",
    })
    client = app.test_client()
    assert client.post("/investigate", json={}).status_code == 401


def test_investigation_is_read_only_and_uses_deterministic_fallback(monkeypatch):
    import agent_service
    monkeypatch.setattr(agent_service, "fetch_alerts", lambda url, token, limit: [
        {"id": 3, "severity": "HIGH", "rule_id": "DET-ML-001", "event_type": "ml_anomaly_detected", "source": "agent"}
    ])
    app = create_app({
        "TESTING": True,
        "AGENT_SERVICE_TOKEN": "agent-test-token",
        "COLLECTOR_TOKEN": "collector-test-token",
        "ALERTS_URL": "http://collector.invalid/alerts",
        "LOCAL_LLM_URL": "",
    })
    client = app.test_client()
    response = client.post("/investigate", json={"limit": 10}, headers={"Authorization": "Bearer agent-test-token"})
    assert response.status_code == 200
    assert response.json["summary_method"] == "deterministic"
    assert response.json["actions_taken"] == []
    assert response.json["agent_mode"] == "read_only_alert_only"
