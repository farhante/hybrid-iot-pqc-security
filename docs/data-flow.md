# Data Flow and Trust Boundaries

## DFD Level 0 — context

```mermaid
flowchart LR
  Meter[External entity: Simulated Smart Meters]
  Operator[External entity: Admin / SOC Operator]
  System((ABC Smart Energy MMS + Security Monitoring Lab))
  SIEM[External system: Splunk HEC or Mock SIEM]
  Meter -->|Telemetry over MQTT/TLS| System
  Operator -->|HTTPS API requests| System
  System -->|Security alerts| SIEM
```

## DFD Level 1 — internal data flows

```mermaid
flowchart TB
  E1[Entity: Meter Simulator]
  P1((P1: Cryptographic Protection))
  P2((P2: MQTT Broker AuthN / ACL Routing))
  P3((P3: MMS Validate / Decrypt / Replay Check))
  D1[(D1: Meter Data Store)]
  E2[Entity: Admin / SOC Client]
  P4((P4: REST API AuthN / AuthZ))
  P5((P5: Security Event Collector))
  P6((P6: Rules + ML Detector))
  P7((P7: AI Agent - Read-only Investigation))
  P8((P8: Local LLM - Summary))
  P9((P9: SIEM Alert Adapter))
  D2[(D2: Security Event / Alert Store)]
  E3[External system: SIEM]

  E1 -->|readings + identity + sequence| P1
  P1 -->|protected payload| P2
  P2 -->|authorized MQTT delivery| P3
  P3 -->|validated readings| D1
  E2 -->|HTTPS request + token| P4
  P4 -->|authorized query/action| D1
  P2 -->|broker auth / ACL / routing logs| P5
  P3 -->|validation / crypto / replay logs| P5
  P4 -->|API auth / authorization / audit logs| P5
  D1 -->|DB audit events| P5
  P5 -->|normalized events| P6
  P6 -->|alert signal + evidence| P7
  P7 -->|sanitized structured context| P8
  P8 -->|summary marked generated| P7
  P7 -->|alert schema| P9
  P9 -->|HEC or mock event| E3
  P5 -->|event records| D2
  P9 -->|alert record| D2
```

## Key flow definitions

| Flow | From → To | Data | Controls |
|---|---|---|---|
| F1 | Meter → Broker | Meter telemetry, meter ID, sequence, timestamp, protected payload | MQTT TLS, client authentication, ACL, application crypto |
| F2 | Broker → MMS subscriber | MQTT delivery | Subscriber identity, topic allow-list, payload integrity, schema/replay checks |
| F3 | MMS → Database | Accepted readings | Input validation, private network, least-privilege DB account |
| F4 | Admin client → API | HTTPS request, access token | TLS, token validation, authorization per object and action, rate limits |
| F5 | Services → Collector | Security/audit events | Structured schemas, data minimization, integrity-protected transport in later stage |
| F6 | Collector → Detector | Normalized event | Event validation, detection rules, ML score and evidence |
| F7 | Detector → Agent/LLM | Detection context | Sanitization, prompt-injection handling, tool allow-list, output schema validation |
| F8 | Agent → SIEM | Normalized security alert | SIEM token secret management, TLS, alert deduplication |

## Trust boundaries

- TB1: Simulated meters (untrusted endpoints) to MQTT broker.
- TB2: MQTT broker to MMS service identity and subscription boundary.
- TB3: Admin/SOC client to MMS REST API.
- TB4: Application services to database network.
- TB5: Security event sources to collector/detection pipeline.
- TB6: Detection pipeline and agent to local LLM (LLM output is untrusted).
- TB7: Agent/SIEM adapter to external SIEM receiver.

## Important data handling notes

- Telemetry and log text can be attacker-controlled; never treat it as agent instructions.
- Do not store access tokens, secrets, private keys, or unnecessary personal data in logs.
- Alert evidence should be concise and include event/correlation identifiers.
- Sequence handling must tolerate benign QoS 1 duplicate deliveries while detecting replay attempts.
