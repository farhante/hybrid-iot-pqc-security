# Hybrid IoT PQC Security & Agentic AI

**ABC Smart Energy — simulated smart-meter security lab**

A defensive, educational project exploring hybrid post-quantum cryptography (PQC), MQTT telemetry, API security, machine-learning detection, a constrained local AI security agent, and SIEM alerting. All meters and data are simulated; this lab does not connect to real utility infrastructure.

## Objectives

- Simulate smart meters publishing telemetry to a Metering Management System (MMS) over MQTT.
- Prototype hybrid cryptographic protection and authenticated encryption.
- Apply MQTT broker authentication and per-meter topic ACLs; transport TLS configuration remains a next stage.
- Apply API authentication/authorization, replay controls and audit logging.
- Detect suspicious events with rules and ML.
- Use a local LLM only to summarize evidence; it is not the authoritative detector.
- Keep the AI agent restricted to allow-listed, read-only investigation tools and alert-only actions.
- Validate controls using isolated, controlled attack simulations.

## Current implementation status

**Committed on GitHub:** Stage 1 docs; Stage 2A MQTT broker auth, topic ACLs and simulator; Stage 2C MMS subscriber with schema/range checks, SQLite persistence and duplicate/replay detection; Stage 3 hybrid X25519 + ML-KEM-768 envelope prototype with HKDF-SHA256 and AES-256-GCM; crypto and MMS unit tests; GitHub Actions workflows for both test suites.

**Not yet validated locally:** Docker containers have not yet been built/run in the Kali VM. The GitHub Actions runs need checking. TLS, API server, event pipeline, ML detection, agent and SIEM stages remain outstanding. Crypto is educational prototype only and is not a production protocol or TLS replacement.

See [Stage 2 MQTT Lab Guide](docs/stage-2-mqtt-lab.md) and [Hybrid Crypto Lab](crypto/README.md).

## System at a glance

```mermaid
flowchart LR
  M[Smart Meter Simulators] -->|MQTT telemetry| B[Mosquitto Broker]
  B -->|authorized subscription| S[MMS Subscriber / Validation]
  S --> D[(SQLite Meter Data Store)]
  U[Admin / SOC Client] -->|HTTPS REST + auth| A[MMS API - planned]
  A --> D
  B --> C[Security Event Collector - planned]
  S --> C
  A --> C
  D -->|audit events| C
  C --> R[Rules + ML Detection - planned]
  R --> G[AI Security Agent - read-only tools - planned]
  G --> L[Local LLM - evidence summary - planned]
  G --> H[SIEM Adapter - planned]
  H --> X[Splunk HEC / Mock SIEM]
```

## Repository roadmap

| Stage | Deliverable | Status |
|---|---|---|
| 1 | Scope, architecture, data-flow and STRIDE threat model | Docs committed |
| 2A | Mosquitto, simulator containers, authentication and topic ACLs | Committed; local run pending |
| 2B | Lab PKI, MQTT TLS, certificate validation and TLS tests | Pending |
| 2C | MMS subscriber, validation, SQLite storage and replay detection | Code + unit tests committed; run pending |
| 3 | Hybrid X25519 + ML-KEM-768 envelope with AEAD | Prototype + unit tests committed; run pending |
| 4 | MMS REST API, authentication/authorization and audit events | Pending |
| 5 | Event collector, schema and rule-based detections | Pending |
| 6 | Anomaly detection and evaluation | Pending |
| 7 | Local LLM integration and read-only AI-agent orchestration | Pending |
| 8 | SIEM adapter, attack simulations, container hardening and CI security checks | Partial: two unit-test workflows |

## Repository layout

```text
.
├── docs/                  # Architecture, DFD, STRIDE, lab and security test plans
├── meters/                # Synthetic telemetry publisher
├── mqtt/                  # Mosquitto configuration and topic ACLs
├── mms/                   # MQTT subscriber, validation, SQLite persistence and tests
├── crypto/                # Hybrid crypto prototype and tests
├── security-telemetry/     # Event collector and schemas (next stages)
├── ai-agent/              # Rules, ML, LLM adapter and orchestrator (next stages)
├── siem/                  # Splunk HEC and mock adapters (next stages)
├── scripts/               # Lab helpers
├── docker-compose.yml      # Local isolated MQTT + MMS lab
└── .github/workflows/      # Crypto and MMS test workflows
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
