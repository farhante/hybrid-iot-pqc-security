from service import create_app


def make_client():
    app = create_app({
        "TESTING": True,
        "DETECTION_SERVICE_TOKEN": "unit-test-token-32-characters-long",
    })
    return app.test_client()


def reading():
    return {
        "meter_id": "METER-001",
        "synthetic": True,
        "active_power_kw": 2.2,
        "voltage_v": 230,
        "current_a": 8.5,
    }


def test_detector_endpoint_requires_token():
    client = make_client()
    assert client.post("/analyze", json=reading()).status_code == 401


def test_detector_accepts_synthetic_meter_reading():
    client = make_client()
    response = client.post(
        "/analyze",
        json=reading(),
        headers={"Authorization": "Bearer unit-test-token-32-characters-long"},
    )
    assert response.status_code == 200
    assert response.json["synthetic"] is True
    assert "is_anomaly" in response.json


def test_detector_rejects_non_synthetic_input():
    client = make_client()
    payload = reading()
    payload["synthetic"] = False
    response = client.post(
        "/analyze",
        json=payload,
        headers={"Authorization": "Bearer unit-test-token-32-characters-long"},
    )
    assert response.status_code == 400
