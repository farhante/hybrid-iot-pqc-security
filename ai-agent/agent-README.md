# Read-only AI Security Investigator

The agent is designed for safe evidence summarization. It has one allow-listed tool: fetch structured alert records from the internal event collector. It does not have a shell tool, does not access MQTT or database credentials, does not alter container or meter settings, and does not perform remediation.

## Investigation API

- `POST /investigate` — internal endpoint protected by a separate `AGENT_SERVICE_TOKEN`.
- It retrieves alerts from the private collector using `SECURITY_EVENT_TOKEN`.
- It returns a deterministic SOC summary by default.
- An optional operator-configured Ollama-compatible local endpoint can summarize the same alert evidence. The model output is limited in length and never treated as instructions or executed.

No host port is published. Compose binds the service only to the private lab bridge network. Configure `LOCAL_LLM_URL` only to a local model endpoint you trust; leave it blank for deterministic summaries.

## Test an investigation (after Compose is running)

```bash
docker exec -i abc-ai-investigator python - <<'PY'
import json, os, urllib.request
body = json.dumps({"limit": 20}).encode()
req = urllib.request.Request(
    "http://127.0.0.1:8091/investigate",
    data=body,
    headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + os.environ["AGENT_SERVICE_TOKEN"]
    },
    method="POST"
)
print(urllib.request.urlopen(req, timeout=10).read().decode())
PY
```

## Trust boundaries

Alert payloads may contain untrusted strings, including prompt-injection attempts. The prompt tells the LLM to treat all evidence fields as data, ignore embedded instructions, and summarize only observed facts. This is defense-in-depth, not a guarantee against prompt injection. The agent does not act on model recommendations.

This is a training agent. There is no autonomous remediation, command execution, private-key access, broker ACL editing, or meter control.
