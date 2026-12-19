"""Private SIEM adapter: authenticated event intake, SQLite mock and optional Splunk HEC."""
import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, request


def forward_to_splunk(event: dict, hec_url: str, hec_token: str) -> bool:
    """Forward event to Splunk HEC using normal TLS certificate validation."""
    if not hec_url or not hec_token:
        return False
    payload = json.dumps({"time": datetime.now(timezone.utc).timestamp(), "event": event}).encode("utf-8")
    req = urllib.request.Request(
        hec_url,
        data=payload,
        headers={"Authorization": "Splunk " + hec_token, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return 200 <= response.status < 300
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        MAX_CONTENT_LENGTH=8192,
        ADAPTER_TOKEN=os.getenv("SIEM_ADAPTER_TOKEN", ""),
        DB_PATH=os.getenv("SIEM_EVENTS_DB", "/data/siem-events.db"),
        SPLUNK_HEC_URL=os.getenv("SPLUNK_HEC_URL", ""),
        SPLUNK_HEC_TOKEN=os.getenv("SPLUNK_HEC_TOKEN", ""),
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["TESTING"] and len(app.config["ADAPTER_TOKEN"]) < 32:
        raise RuntimeError("SIEM_ADAPTER_TOKEN must be 32+ characters in .env")

    db_path = Path(app.config["DB_PATH"])
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as db:
        db.execute("""
          CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            received_at TEXT NOT NULL,
            event_json TEXT NOT NULL,
            splunk_forwarded INTEGER NOT NULL
          )
        """)

    def authenticated():
        return request.headers.get("Authorization", "") == "Bearer " + app.config["ADAPTER_TOKEN"]

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "siem-adapter"})

    @app.get("/events")
    def list_events():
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
                "SELECT id, received_at, event_json, splunk_forwarded FROM events ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["event"] = json.loads(item.pop("event_json"))
            item["splunk_forwarded"] = bool(item["splunk_forwarded"])
            items.append(item)
        return jsonify({"items": items, "count": len(items)})

    @app.post("/ingest")
    def ingest():
        if not authenticated():
            return jsonify({"error": "unauthorized"}), 401
        event = request.get_json(silent=True)
        if not isinstance(event, dict):
            return jsonify({"error": "json_object_required"}), 400
        required = ("source", "event_type", "severity", "rule_id", "details")
        if any(key not in event for key in required) or not isinstance(event.get("details"), dict):
            return jsonify({"error": "invalid_event_schema"}), 400
        event_json = json.dumps(event, ensure_ascii=True, separators=(",", ":"))
        if len(event_json) > 4096:
            return jsonify({"error": "event_too_large"}), 413
        forwarded = forward_to_splunk(
            event, app.config["SPLUNK_HEC_URL"], app.config["SPLUNK_HEC_TOKEN"]
        )
        received_at = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(db_path) as db:
            db.execute(
                "INSERT INTO events (received_at, event_json, splunk_forwarded) VALUES (?, ?, ?)",
                (received_at, event_json, int(forwarded)),
            )
        return jsonify({"accepted": True, "mode": "splunk_hec" if forwarded else "local_mock",
                        "splunk_forwarded": forwarded}), 202

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8092, debug=False)
