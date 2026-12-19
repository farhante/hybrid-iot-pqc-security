"""Private lab security-event collector with token-authenticated ingestion and deterministic rules."""
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, request

EVENT_RULES = {
    "replay_or_duplicate_detected": ("HIGH", "DET-MQTT-001", "Potential MQTT replay or duplicate sequence"),
    "telemetry_rejected": ("MEDIUM", "DET-MMS-001", "MMS rejected telemetry validation"),
    "mqtt_authentication_failed": ("MEDIUM", "DET-MQTT-002", "MQTT client authentication failure"),
    "mqtt_acl_denied": ("MEDIUM", "DET-MQTT-003", "MQTT topic authorization denied"),
    "api_authentication_failed": ("MEDIUM", "DET-API-001", "API login authentication failure"),
    "api_unauthorized": ("LOW", "DET-API-002", "API access attempt without valid authorization"),
}


def evaluate_event(event_type: str):
    rule = EVENT_RULES.get(event_type)
    if not rule:
        return None
    severity, rule_id, title = rule
    return {"rule_id": rule_id, "severity": severity, "title": title}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=8192,
        EVENT_TOKEN=os.getenv("SECURITY_EVENT_TOKEN", ""),
        DB_PATH=os.getenv("SECURITY_EVENTS_DB", "/data/events.db"),
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["TESTING"] and len(app.config["EVENT_TOKEN"]) < 32:
        raise RuntimeError("SECURITY_EVENT_TOKEN must be at least 32 characters in local .env")

    db_path = Path(app.config["DB_PATH"])
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS events (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              received_at TEXT NOT NULL,
              source TEXT NOT NULL,
              event_type TEXT NOT NULL,
              severity TEXT,
              rule_id TEXT,
              details_json TEXT NOT NULL
            )
        """)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "security-event-collector"})

    @app.post("/events")
    def ingest():
        authorization = request.headers.get("Authorization", "")
        expected = "Bearer " + app.config["EVENT_TOKEN"]
        if not app.config["EVENT_TOKEN"] or authorization != expected:
            return jsonify({"error": "unauthorized"}), 401
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify({"error": "invalid_json_object"}), 400
        source = body.get("source")
        event_type = body.get("event_type")
        details = body.get("details", {})
        if source not in {"mqtt", "mms", "api", "agent", "lab"}:
            return jsonify({"error": "invalid_source"}), 400
        if event_type not in EVENT_RULES and event_type not in {
            "telemetry_accepted", "mms_connected", "collector_test_event"
        }:
            return jsonify({"error": "invalid_event_type"}), 400
        if not isinstance(details, dict):
            return jsonify({"error": "details_must_be_object"}), 400
        # Bound detail payload and keep untrusted values as JSON data, never commands.
        details_json = json.dumps(details, separators=(",", ":"), ensure_ascii=True)
        if len(details_json) > 4096:
            return jsonify({"error": "details_too_large"}), 413
        detection = evaluate_event(event_type)
        received_at = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(db_path) as db:
            db.execute(
                "INSERT INTO events (received_at, source, event_type, severity, rule_id, details_json) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (received_at, source, event_type,
                 detection["severity"] if detection else None,
                 detection["rule_id"] if detection else None, details_json),
            )
        return jsonify({"accepted": True, "detection": detection}), 202

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8080, debug=False)
