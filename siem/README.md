# SIEM Adapter Lab

The private SIEM adapter accepts authenticated normalized alert records from the collector. It stores each event in its own SQLite named volume and optionally forwards to Splunk HTTP Event Collector (HEC).

## Mock mode (default)

Leave `SPLUNK_HEC_URL` and `SPLUNK_HEC_TOKEN` blank in local `.env`. The adapter retains incoming alerts locally and responds with `mode: local_mock`. No host port is published.

To inspect stored mock events without exposing the service port, run this in Kali:

```bash
docker exec -i abc-siem-adapter python - <<'PY'
import json, os, urllib.request
req = urllib.request.Request(
    "http://127.0.0.1:8092/events?limit=20",
    headers={"Authorization": "Bearer " + os.environ["SIEM_ADAPTER_TOKEN"]},
    method="GET"
)
print(urllib.request.urlopen(req, timeout=3).read().decode())
PY
```

## Optional Splunk HEC mode

Configure locally:
- `SPLUNK_HEC_URL`: your authorized Splunk HEC event endpoint, usually ending in `/services/collector/event`.
- `SPLUNK_HEC_TOKEN`: HEC token for the intended lab index/endpoint.

Use a unique `SIEM_ADAPTER_TOKEN` for internal collector-to-adapter authentication. Do not commit any HEC URL containing sensitive parameters or any token. The adapter uses normal TLS certificate verification and does not disable certificate checks. If HEC is unreachable, events remain in local mock storage; the API response indicates forwarding did not succeed.

## Event schema

```json
{
  "source": "collector",
  "event_type": "ml_anomaly_detected",
  "severity": "HIGH",
  "rule_id": "DET-ML-001",
  "received_at": "ISO-8601 timestamp",
  "details": {
    "meter_id": "METER-001",
    "synthetic": true
  }
}
```

The collector posts rule-mapped detections to this adapter over the private Docker bridge. No remediation is triggered by the adapter.
