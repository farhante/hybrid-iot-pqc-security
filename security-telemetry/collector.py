"""Private lab security-event collector with token-authenticated intake and rules."""
import json
import os
import sqlite3
import urllib.error
import urllib.request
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
    "ml_anomaly_detected": ("HIGH", "DET-ML-001", "ML detector flagged anomalous synthetic telemetry"),
}


def evaluate_event(event_type: str):
    rule = EVENT_RULES.get(event_type)
    if not rule:
        return None
    severity, rule_id, title = rule
    return {"rule_id": rule_id, "severity": severity, "title": title}


def forward_to_siem(event: dict, endpoint: str, token: str) -> bool:
    """Forward detection to private SIEM adapter using a separate bearer secret."""
    if not endpoint or len(token) < 32:
        return False
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(event, separators=(",", ":")).encode("utf-8"),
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
        MAX_CONTENT_LENGTH=8192,
        EVENT_TOKEN=os.getenv("SECURITY_EVENT_TOKEN", ""),
        DB_PATH=os.getenv("SECURITY_EVENTS_DB", "/data/events.db"),
        SIEM_URL=os.getenv("SIEM_URL", ""),
        SIEM_ADAPTER_TOKEN=os.getenv("SIEM_ADAPTER_TOKEN", ""),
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

    def authenticated():
        authorization = request.headers.get("Authorization", "")
        return bool(app.config["EVENT_TOKEN"]) and authorization == "Bearer " + app.config["EVENT_TOKEN"]

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "security-event-collector"})

    @app.get("/alerts")
    def alerts():
        if not authenticated():
            return jsonify({"error": "unauthorized"}), 401
        try:
            limit = int(request.args.get("limit", "50"))
        except ValueError:
            return jsonify({"error": "invalid_limit"}), 400
        limit = max(1, min(limit, 200))
        with sqlite3.connect(db_path) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute(
                "SELECT id, received_at, source, event_type, severity, rule_id, details_json "
                "FROM events WHERE severity IS NOT NULL ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["details"] = json.loads(item.pop("details_json"))
            items.append(item)
        return jsonify({"items": items, "count": len(items)})

    @app.post("/events")
    def ingest():
        if not authenticated():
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
        forwarded = False
        if detection:
            siem_event = {
                "source": "collector",
                "event_type": event_type,
                "severity": detection["severity"],
                "rule_id": detection["rule_id"],
                "received_at": received_at,
                "details": details,
            }
            forwarded = forward_to_siem(
                siem_event, app.config["SIEM_URL"], app.config["SIEM_ADAPTER_TOKEN"]
            )
        return jsonify({"accepted": True, "detection": detection, "siem_forwarded": forwarded}), 202

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8080, debug=False)
