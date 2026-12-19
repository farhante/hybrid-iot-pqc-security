"""MMS MQTT TLS subscriber with schema checks, SQLite persistence and replay detection."""
import json
import os
import sqlite3
import ssl
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt
from validation import validate

BROKER = os.getenv("MQTT_HOST", "broker")
PORT = int(os.getenv("MQTT_PORT", "8883"))
USERNAME = os.getenv("MQTT_USERNAME", "mms_sub")
PASSWORD = os.getenv("MQTT_PASSWORD", "")
MQTT_CA_CERT = os.getenv("MQTT_CA_CERT", "/certs/ca.crt")
DB_PATH = Path(os.getenv("MMS_DB_PATH", "/data/telemetry.db"))
SECURITY_EVENT_URL = os.getenv("SECURITY_EVENT_URL", "")
SECURITY_EVENT_TOKEN = os.getenv("SECURITY_EVENT_TOKEN", "")
MAX_PAYLOAD_BYTES = 4096

if not PASSWORD:
    raise SystemExit("MMS MQTT_PASSWORD is required; provide it through local .env.")
if not os.path.isfile(MQTT_CA_CERT):
    raise SystemExit("MQTT CA certificate not found; run scripts/generate-mqtt-certs.sh first.")

DB_PATH.parent.mkdir(parents=True, exist_ok=True)
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.execute("""
CREATE TABLE IF NOT EXISTS telemetry (
  meter_id TEXT NOT NULL,
  message_id TEXT NOT NULL UNIQUE,
  sequence INTEGER NOT NULL,
  timestamp TEXT NOT NULL,
  active_power_kw REAL NOT NULL,
  voltage_v REAL NOT NULL,
  current_a REAL NOT NULL,
  received_at TEXT NOT NULL,
  UNIQUE(meter_id, sequence)
)
""")
db.commit()


def forward_security_event(event_type: str, fields: dict):
    """Forward only detections to the internal collector; failure never blocks telemetry handling."""
    if event_type not in {"telemetry_rejected", "replay_or_duplicate_detected"}:
        return False
    if not SECURITY_EVENT_URL or len(SECURITY_EVENT_TOKEN) < 32:
        return False
    allowed_keys = ("meter_id", "message_id", "sequence", "reason", "topic", "size")
    details = {}
    for key in allowed_keys:
        if key in fields:
            value = fields[key]
            if isinstance(value, str):
                details[key] = value[:256]
            elif isinstance(value, (int, float, bool)) or value is None:
                details[key] = value
    payload = json.dumps({"source": "mms", "event_type": event_type, "details": details},
                         separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(
        SECURITY_EVENT_URL,
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + SECURITY_EVENT_TOKEN},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=2) as response:
            return response.status == 202
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def emit(event: str, **fields):
    print(json.dumps({"event": event, "time_utc": datetime.utcnow().isoformat() + "Z", **fields},
                     separators=(",", ":"), sort_keys=True), flush=True)
    forward_security_event(event, fields)


def on_connect(client, _userdata, _flags, reason_code, _properties):
    if reason_code == 0:
        client.subscribe("meters/+/telemetry", qos=1)
        emit("mms_connected", broker=BROKER, subscription="meters/+/telemetry", transport="mqtt_tls_1_3")
    else:
        emit("mms_connect_failed", reason=str(reason_code))


def on_message(_client, _userdata, message):
    if len(message.payload) > MAX_PAYLOAD_BYTES:
        emit("telemetry_rejected", reason="payload_too_large", topic=message.topic, size=len(message.payload))
        return
    try:
        payload = json.loads(message.payload.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("payload must be JSON object")
        row = validate(payload, message.topic)
        db.execute(
            "INSERT INTO telemetry VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (*row, datetime.utcnow().isoformat() + "Z"),
        )
        db.commit()
        emit("telemetry_accepted", meter_id=row[0], message_id=row[1], sequence=row[2])
    except sqlite3.IntegrityError:
        db.rollback()
        emit("replay_or_duplicate_detected", topic=message.topic, qos=message.qos)
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        emit("telemetry_rejected", topic=message.topic, reason=str(exc))


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="abc-mms-subscriber", protocol=mqtt.MQTTv5)
client.username_pw_set(USERNAME, PASSWORD)
tls_context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=MQTT_CA_CERT)
tls_context.minimum_version = ssl.TLSVersion.TLSv1_3
tls_context.maximum_version = ssl.TLSVersion.TLSv1_3
client.tls_set_context(tls_context)  # certificate and broker hostname validation enabled
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT, keepalive=30)
try:
    client.loop_forever()
finally:
    db.close()
