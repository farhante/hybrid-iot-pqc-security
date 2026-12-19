# Architecture Baseline

## Purpose
The lab models a defensive smart-meter telemetry environment for ABC Smart Energy. Every meter is simulated. There is no connection to real utility equipment.

## Logical components

| Component | Responsibility | Exposure / trust rule |
|---|---|---|
| Meter simulator | Generate readings, identity and sequence metadata; publish telemetry | MQTT client identity; may publish only its own topic |
| Hybrid crypto module | Prototype key establishment, payload encryption and signatures | Private keys remain local to the component; never log key material |
| MQTT broker (Mosquitto) | Authenticate clients, TLS transport, route MQTT messages | Broker port 8883 lab-side; enforce per-client ACL |
| MMS subscriber | Subscribe, validate, decrypt, schema-check and replay-check messages | Trusted service identity; rejects invalid messages |
| MMS REST API | Provide authenticated and authorized administrative/read operations | HTTPS; authorization checked per resource/action |
| Meter database | Persist validated readings and audit records | Private container network; no host-published DB port |
| Security event collector | Normalize broker, MMS, API, crypto and database events | Read-only ingestion; event payloads treated as untrusted |
| Rules/ML detector | Detect suspicious behavior and attach evidence | No control-plane access; versioned models and evaluation |
| AI security agent | Investigate through explicit allow-listed read-only tools; compose alert | Alert-only; no shell, key, ACL, or device command privileges |
| Local LLM | Explain evidence in structured format | Non-authoritative; outputs validated and marked generated |
| SIEM adapter | Forward normalized alert to Splunk HEC or mock receiver | Dedicated token stored outside source control |

## Architecture diagram

```mermaid
flowchart TB
  subgraph Meter_Zone[Simulated Meter Zone]
    M1[METER-001 Simulator]
    M2[METER-002 Simulator]
    M3[METER-003 Simulator]
    CR[Hybrid Payload Crypto / Signatures]
    M1 --> CR
    M2 --> CR
    M3 --> CR
  end
  subgraph Transport_Zone[Messaging Zone]
    MB[Mosquitto MQTT Broker\nTLS + client auth + topic ACL]
  end
  subgraph MMS_Zone[Management Zone]
    SUB[MMS Subscriber\nIntegrity + schema + replay validation]
    API[MMS REST API\nHTTPS + AuthN/AuthZ]
    DB[(Meter Data Store)]
    SUB --> DB
    API --> DB
  end
  CR -->|MQTT publish| MB
  MB -->|authorized subscribe| SUB
  CLIENT[Admin / SOC Client] -->|HTTPS requests| API
  subgraph Detection_Zone[Security Monitoring Zone]
    COL[Event Collector / Normalizer]
    DET[Rules + ML Detection]
    AG[AI Agent\nRead-only tools / Alert-only]
    LLM[Local LLM\nEvidence summary only]
    COL --> DET --> AG
    AG <--> |sanitized evidence| LLM
  end
  MB -->|broker audit| COL
  SUB -->|validation and replay events| COL
  API -->|auth and API audit| COL
  DB -->|audit events| COL
  AG --> SIEM[SIEM Adapter]
  SIEM --> SPL[Splunk HEC / Mock SIEM]
```

## Security design principles

- Separate simulated device, messaging, management/data, and monitoring zones.
- Minimize published container ports; service-to-service traffic uses private Docker networks.
- TLS protects transport; application-level cryptographic protection is evaluated separately and does not replace TLS.
- Validate message authenticity, integrity, identity binding, schema, timestamp and sequence number before accepting data.
- MQTT QoS 1 can deliver duplicates; idempotency and replay defenses are required.
- API authorization is object- and action-specific; authentication alone is insufficient.
- AI consumes sanitized evidence and untrusted logs, and cannot perform remediation autonomously in the initial scope.

## Proposed cryptographic profile (prototype, not production certification)

- Hybrid key establishment candidate: X25519 + ML-KEM-768 (FIPS 203).
- KDF: HKDF-SHA-256 with protocol/context binding and transcript inputs.
- Payload encryption: AES-256-GCM; nonce uniqueness under each key is mandatory.
- Signatures: Ed25519 + ML-DSA-65 (FIPS 204) prototype profile.
- Transport: TLS 1.3 with a lab PKI. Root CA private key kept offline.
- Key separation: distinct keys for key establishment, encryption, and signing.
- Implementation must state library/version, interoperability assumptions, and known limitations; do not claim FIPS validation.

## Deployment stages

1. Documentation and threat model.
2. MQTT broker, simulator, MMS subscriber and private network.
3. Crypto prototype and validation tests.
4. REST API, authorization and audit.
5. Security telemetry, rules and ML.
6. Agent, local LLM and SIEM adapter.
7. Attack simulations and CI/container security checks.
