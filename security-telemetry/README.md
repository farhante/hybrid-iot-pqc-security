# Security Event Collector Lab

The collector is a private service on the Docker bridge network. It accepts a bounded JSON event envelope over HTTP at `http://security-event-collector:8080/events`; no host port is published.

## Event contract

```json
{
  "source": "mms",
  "event_type": "replay_or_duplicate_detected",
  "details": {
    "meter_id": "METER-001",
    "topic": "meters/METER-001/telemetry"
  }
}
```

Accepted source values: `mqtt`, `mms`, `api`, `agent`, `lab`.

Current rule IDs:
- `DET-MQTT-001`: duplicate/replay event — HIGH.
- `DET-MMS-001`: telemetry rejected by validation — MEDIUM.
- `DET-MQTT-002`: MQTT authentication failure — MEDIUM.
- `DET-MQTT-003`: MQTT ACL denial — MEDIUM.
- `DET-API-001`: API authentication failure — MEDIUM.
- `DET-API-002`: API unauthorized request — LOW.

This collector only maps recognized event types to deterministic alerts. It does not claim to be ML-based detection. The sender integrations and full SIEM forwarding are separate later stages.

## Authenticate a test event

Set a unique 32+ character `SECURITY_EVENT_TOKEN` in local `.env`, then run the compose lab. Since the collector is not published on the host, use the container's local Python runtime to send a controlled test event without displaying the bearer token:

```bash
docker exec -i abc-security-event-collector python - <<'PY'
import json, os, urllib.request
body = json.dumps({
    "source": "lab",
    "event_type": "replay_or_duplicate_detected",
    "details": {"meter_id": "METER-001", "synthetic": True}
}).encode()
req = urllib.request.Request(
    "http://127.0.0.1:8080/events",
    data=body,
    headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + os.environ["SECURITY_EVENT_TOKEN"]
    },
    method="POST"
)
print(urllib.request.urlopen(req, timeout=3).read().decode())
PY
```

The response should include an accepted flag and a HIGH severity detection. Do not copy real customer telemetry or credentials into this lab. Collector persistence uses a separate named Docker volume.
