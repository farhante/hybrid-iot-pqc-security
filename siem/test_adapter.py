from adapter import create_app, forward_to_splunk


def test_mock_adapter_ingests_and_persists_event(tmp_path, monkeypatch):
    monkeypatch.setattr("adapter.forward_to_splunk", lambda event, url, token: False)
    app = create_app({
        "TESTING": True,
        "ADAPTER_TOKEN": "adapter-test-token",
        "DB_PATH": str(tmp_path / "siem.db"),
        "SPLUNK_HEC_URL": "",
        "SPLUNK_HEC_TOKEN": "",
    })
    client = app.test_client()
    event = {
        "source": "collector",
        "event_type": "ml_anomaly_detected",
        "severity": "HIGH",
        "rule_id": "DET-ML-001",
        "details": {"meter_id": "METER-001", "synthetic": True},
    }
    headers = {"Authorization": "Bearer adapter-test-token"}
    assert client.post("/ingest", json=event).status_code == 401
    response = client.post("/ingest", json=event, headers=headers)
    assert response.status_code == 202
    assert response.json["mode"] == "local_mock"
    assert response.json["splunk_forwarded"] is False

    assert client.get("/events").status_code == 401
    listed = client.get("/events?limit=10", headers=headers)
    assert listed.status_code == 200
    assert listed.json["count"] == 1
    assert listed.json["items"][0]["event"]["rule_id"] == "DET-ML-001"


def test_event_schema_is_validated(tmp_path):
    app = create_app({"TESTING": True, "ADAPTER_TOKEN": "adapter-token", "DB_PATH": str(tmp_path / "siem.db")})
    client = app.test_client()
    response = client.post("/ingest", json={"source": "collector"},
                           headers={"Authorization": "Bearer adapter-token"})
    assert response.status_code == 400


def test_hec_disabled_without_config():
    assert forward_to_splunk({"event_type": "test"}, "", "") is False
