"""Internal authenticated endpoint for anomaly assessment of synthetic readings."""
import json
import os
import urllib.error
import urllib.request

from flask import Flask, jsonify, request

from detection import analyze_reading, fit_model

ALLOWED_METERS = {"METER-001", "METER-002", "METER-003"}


def forward_anomaly(result: dict, meter_id: str) -> bool:
    """Send a minimal ML anomaly alert to the private collector; never block scoring."""
    endpoint = os.getenv("SECURITY_EVENT_URL", "")
    token = os.getenv("SECURITY_EVENT_TOKEN", "")
    if not endpoint or len(token) < 32:
        return False
    event = {
        "source": "agent",
        "event_type": "ml_anomaly_detected",
        "details": {
            "meter_id": meter_id,
            "rule_reasons": result.get("rule_reasons", []),
            "model_prediction": result.get("model_prediction"),
            "model_decision_score": result.get("model_decision_score"),
            "synthetic": True,
        },
    }
    request_data = json.dumps(event, separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=request_data,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + token},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=3) as response:
            return response.status == 202
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=4096,
        DETECTION_SERVICE_TOKEN=os.getenv("DETECTION_SERVICE_TOKEN", ""),
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["TESTING"] and len(app.config["DETECTION_SERVICE_TOKEN"]) < 32:
        raise RuntimeError("DETECTION_SERVICE_TOKEN must be at least 32 characters in .env")
    model = fit_model(sample_count=2500, random_state=42)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "synthetic-ml-detector"})

    @app.post("/analyze")
    def analyze():
        if request.headers.get("Authorization", "") != "Bearer " + app.config["DETECTION_SERVICE_TOKEN"]:
            return jsonify({"error": "unauthorized"}), 401
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or body.get("synthetic") is not True:
            return jsonify({"error": "synthetic_json_object_required"}), 400
        meter_id = body.get("meter_id")
        if meter_id not in ALLOWED_METERS:
            return jsonify({"error": "invalid_meter_id"}), 400
        try:
            result = analyze_reading(body, model)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        if result["is_anomaly"]:
            result["collector_alert_forwarded"] = forward_anomaly(result, meter_id)
        return jsonify(result), 200

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8090, debug=False)
