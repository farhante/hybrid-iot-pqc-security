# Synthetic ML Detector Lab

This service trains an Isolation Forest from generated synthetic smart-meter baseline data at startup. No real meter/customer data is used.

## Model + rule logic

Features are active power (kW), voltage (V), and current (A). The deterministic range rules flag values outside the simulator's nominal baseline ranges, while the Isolation Forest adds a complementary unsupervised anomaly score. Values outside broad lab safety bounds are rejected instead of scored.

The service exposes a private internal endpoint:
- `GET /health`
- `POST /analyze` — requires `Authorization: Bearer <DETECTION_SERVICE_TOKEN>`

No host port is published in Compose. It is intended for calls from other containers on the isolated bridge network. The training model is recreated in-memory when the container starts.

## Send a synthetic test reading

Set `DETECTION_SERVICE_TOKEN` locally in `.env`, then build/run Compose. The command below uses the detector container itself and does not print the token:

```bash
docker exec -i abc-ml-detector python - <<'PY'
import json, os, urllib.request
body = json.dumps({
    "meter_id": "METER-001",
    "synthetic": True,
    "active_power_kw": 2.2,
    "voltage_v": 250.0,
    "current_a": 8.5
}).encode()
req = urllib.request.Request(
    "http://127.0.0.1:8090/analyze",
    data=body,
    headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + os.environ["DETECTION_SERVICE_TOKEN"]
    },
    method="POST"
)
print(urllib.request.urlopen(req, timeout=10).read().decode())
PY
```

The returned JSON includes a boolean anomaly verdict, rule reasons, model prediction and decision score. A high/low score is model-specific and should be evaluated against the generated baseline rather than interpreted as a universal risk metric.

## Limitations and safeguards

- Synthetic-only model; no production/field-data claims.
- Model is not a replacement for deterministic safety rules or analyst review.
- The endpoint requires a separate shared bearer secret and is not exposed to the host.
- Event forwarding from MMS/API into the collector and ML pipeline remains an integration task.
- No automated remediation or control actions are implemented.
