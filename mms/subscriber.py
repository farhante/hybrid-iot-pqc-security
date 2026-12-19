"""MMS MQTT subscriber with schema checks, SQLite persistence and replay detection."""
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt
from validation import validate

BROKER = os.getenv("MQTT_HOST", "broker")
PORT = int(os.getenv("MQTT_PORT", "1883"))
USERNAME = os.getenv("MQTT_USERNAME", "mms_sub")
PASSWORD = os.getenv("MQTT_PASSWORD", "")
DB_PATH = Path(os.getenv("MMS_DB_PATH", "/data/telemetry.db"))
MAX_PAYLOAD_BYTES = 4096

if not PASSWORD:
    raise SystemExit("MMS MQTT_PASSWORD is required; provide it through local .env.")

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


def emit(event: str, **fields):
    print(json.dumps({"event": event, "time_utc": datetime.utcnow().isoformat() + "Z", **fields},
                     separators=(",", ":"), sort_keys=True), flush=True)


def on_connect(client, _userdata, _flags, reason_code, _properties):
    if reason_code == 0:
        client.subscribe("meters/+/telemetry", qos=1)
        emit("mms_connected", broker=BROKER, subscription="meters/+/telemetry")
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
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT, keepalive=30)
try:
    client.loop_forever()
finally:
    db.close()
