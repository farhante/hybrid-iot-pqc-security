# Hybrid IoT PQC Security & Agentic AI

**ABC Smart Energy — simulated smart-meter security lab**

A defensive, educational project exploring hybrid post-quantum cryptography (PQC), MQTT telemetry, API security, machine-learning detection, a constrained local AI security agent, and SIEM alerting. All meters and data are simulated; this lab does not connect to real utility infrastructure.

## Objectives

- Simulate smart meters publishing telemetry to a Metering Management System (MMS) over MQTT.
- Prototype hybrid cryptographic protection and authenticated encryption.
- Apply MQTT broker authentication and per-meter topic ACLs; add TLS in the next MQTT lab substage.
- Apply API authentication/authorization, replay controls and audit logging.
- Detect suspicious events with rules and ML.
- Use a local LLM only to summarize evidence; it is not the authoritative detector.
- Keep the AI agent restricted to allow-listed, read-only investigation tools and alert-only actions.
- Validate controls using isolated, controlled attack simulations.

## Current implementation status

**Stage 2A — MQTT authentication, topic ACLs, and simulator foundation added to GitHub.** The compose lab publishes broker port 1883 only to host loopback (127.0.0.1) and confines services to a private Docker bridge. The initial MQTT transport is not TLS-protected yet; the lab guide explicitly scopes this to local testing. TLS on port 8883 and certificate validation are the next implementation step before expanding exposure.

See [Stage 2 MQTT Lab Guide](docs/stage-2-mqtt-lab.md).

## System at a glance

```mermaid
flowchart LR
  M[Smart Meter Simulators] -->|MQTT telemetry| B[Mosquitto Broker]
  B -->|authorized subscription| S[MMS Subscriber / Validation]
  S --> D[(Meter Data Store)]
  U[Admin / SOC Client] -->|HTTPS REST + auth| A[MMS API]
  A --> D
  B --> C[Security Event Collector]
  S --> C
  A --> C
  D -->|audit events| C
  C --> R[Rules + ML Detection]
  R --> G[AI Security Agent - read-only tools]
  G --> L[Local LLM - evidence summary]
  G --> H[SIEM Adapter]
  H --> X[Splunk HEC / Mock SIEM]
```

## Repository roadmap

| Stage | Deliverable | Status |
|---|---|---|
| 1 | Scope, architecture, data-flow and STRIDE threat model | Docs committed |
| 2A | Mosquitto, simulator containers, authentication and topic ACLs | Starter implementation committed |
| 2B | Lab PKI, MQTT TLS 1.3 listener, certificate validation and TLS tests | Next |
| 2C | MMS subscriber, payload validation and replay handling | Planned |
| 3 | Hybrid cryptographic envelope/signature prototypes | Planned |
| 4 | MMS REST API, authentication/authorization and audit events | Planned |
| 5 | Event collector, schema and rule-based detections | Planned |
| 6 | Anomaly detection and evaluation | Planned |
| 7 | Local LLM integration and read-only AI-agent orchestration | Planned |
| 8 | SIEM adapter, attack simulations, container hardening and CI security checks | Planned |

## Planned repository layout

```text
.
├── docs/                  # Architecture, DFD, STRIDE, lab and security test plans
├── meters/                # Synthetic telemetry publisher
├── mqtt/                  # Mosquitto configuration and topic ACLs
├── mms/                   # Subscriber, REST API, persistence (planned)
├── crypto/                # Hybrid crypto prototype and PKI (planned)
├── security-telemetry/     # Event collector and schemas (planned)
├── ai-agent/              # Rules, ML, LLM adapter and orchestrator (planned)
├── siem/                  # Splunk HEC and mock adapters (planned)
├── tests/                 # Unit, integration and security tests (planned)
├── scripts/               # Lab helpers
├── docker-compose.yml      # Local isolated MQTT lab
└── .github/workflows/      # CI/security scanning (planned)
```

## Safety and security principles

- Synthetic meter identities, readings, passwords and keys only.
- Keep tests isolated to systems you own and are authorized to assess.
- Never commit .env files, access tokens, private keys or sensitive customer data.
- AI agent begins alert-only: no shell, private-key access, broker ACL modification or meter control.
- Telemetry and log strings are untrusted input, including prompt-injection attempts.
- Cryptographic profiles are prototypes; no FIPS validation or production-readiness claim is made.

## Learning approach

We implement in small steps, explain commands/configurations and validate security outcomes in the Kali Linux lab VM. The focus is cybersecurity, architecture, controls and test evidence—not general-purpose application development.

## References

- [NIST FIPS 203 — ML-KEM](https://csrc.nist.gov/pubs/fips/203/final)
- [NIST FIPS 204 — ML-DSA](https://csrc.nist.gov/pubs/fips/204/final)
- [OASIS MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
- [MITRE ATT&CK](https://attack.mitre.org/)
- [Mosquitto documentation](https://mosquitto.org/documentation/)
