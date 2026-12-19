"""Synthetic smart-meter telemetry publisher for the isolated lab."""
import json
import os
import random
import signal
import time
import uuid
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

METER_ID = os.getenv("METER_ID", "METER-001")
MQTT_HOST = os.getenv("MQTT_HOST", "broker")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", METER_ID)
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")
PUBLISH_INTERVAL = float(os.getenv("PUBLISH_INTERVAL", "5"))

if not MQTT_PASSWORD:
    raise SystemExit("MQTT_PASSWORD must be supplied via local environment; do not hardcode credentials.")

running = True

def stop(_signum, _frame):
    global running
    running = False

signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"sim-{METER_ID}", protocol=mqtt.MQTTv5)
client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

# Stage 2 first exercise uses broker authentication on loopback-only lab port.
# TLS context is added as a follow-up lab task; do not deploy this configuration beyond the local lab.
client.connect(MQTT_HOST, MQTT_PORT, keepalive=30)
client.loop_start()

sequence = 0
try:
    while running:
        sequence += 1
        payload = {
            "meter_id": METER_ID,
            "message_id": str(uuid.uuid4()),
            "sequence": sequence,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "active_power_kw": round(random.uniform(0.2, 4.8), 3),
            "voltage_v": round(random.uniform(218.0, 242.0), 2),
            "current_a": round(random.uniform(0.5, 20.0), 2),
            "synthetic": True,
        }
        topic = f"meters/{METER_ID}/telemetry"
        result = client.publish(topic, json.dumps(payload), qos=1, retain=False)
        result.wait_for_publish(timeout=5)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            print(f"publish failed: rc={result.rc}", flush=True)
        else:
            print(f"published {topic} sequence={sequence}", flush=True)
        time.sleep(PUBLISH_INTERVAL)
finally:
    client.loop_stop()
    client.disconnect()
