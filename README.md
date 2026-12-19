# Hybrid IoT PQC Security & Agentic AI

**ABC Smart Energy — simulated smart-meter security lab**

A defensive, educational project exploring hybrid post-quantum cryptography (PQC), MQTT telemetry, API security, machine-learning detection, a constrained local AI security agent, and SIEM alerting. All meters and data are simulated; this lab does not connect to real utility infrastructure.

## Objectives

- Simulate smart meters publishing telemetry to a Metering Management System (MMS) over MQTT.
- Prototype hybrid post-quantum + classical cryptographic protection and authenticated encryption.
- Apply MQTT broker authentication and per-meter topic ACLs; transport TLS remains a planned stage.
- Apply API authentication/authorization, replay controls and audit logging.
- Detect suspicious events with deterministic rules and an Isolation Forest model trained on synthetic data.
- Use an optional local LLM only to summarize evidence; it is not the authoritative detector.
- Keep the AI agent restricted to allow-listed, read-only investigation tools and alert-only actions.
- Validate controls using isolated, controlled attack simulations.

## Current implementation status

**Committed on GitHub:** Stage 1 documentation; Stage 2A MQTT auth, per-meter ACLs and simulators; Stage 2C MMS subscriber with schema/range checks, SQLite persistence and replay detection; Stage 3 hybrid X25519 + ML-KEM-768 envelope prototype with HKDF-SHA256 and AES-256-GCM; Stage 4 read-only MMS REST API with hashed-password login and short-lived JWT; Stage 5 private security event collector and deterministic rules; Stage 6 synthetic baseline Isolation Forest detector with anomaly forwarding to collector; Stage 7 read-only AI investigator which fetches alerts and uses deterministic summary or optional local LLM. Five GitHub Actions unit-test workflows are authored for the components.

**Not yet validated locally:** Docker images have not yet been built/run in Kali, and GitHub Actions results still need review. Event intake is wired from the ML detector, but MQTT/MMS/API event sources are not yet automatically forwarding events. SIEM integration and MQTT TLS remain outstanding. API lab port is HTTP loopback only; do not expose it. Crypto, ML and agent behavior are educational prototypes.

Guides: [MQTT lab](docs/stage-2-mqtt-lab.md), [Hybrid crypto lab](crypto/README.md), [MMS API lab](api/README.md), [Security event collector lab](security-telemetry/README.md), [ML detector lab](ai-agent/README.md), [AI investigator guide](ai-agent/agent-README.md).

## System at a glance

```mermaid
flowchart LR
  M[Smart Meter Simulators] -->|MQTT telemetry| B[Mosquitto Broker]
  B -->|authorized subscription| S[MMS Subscriber / Validation]
  S --> D[(SQLite Meter Data Store)]
  U[Admin / SOC Client] -->|REST + JWT - local HTTP lab only| A[MMS API]
  A --> D
  S -. planned event forwarding .-> C[Private Security Event Collector]
  A -. planned event forwarding .-> C
  R[Isolation Forest + range rules] -->|anomaly alert| C
  C -->|read-only alert fetch| G[AI Security Investigator]
  G -->|evidence summary only| L[Optional Local LLM]
  C -. planned integration .-> H[SIEM Adapter]
  H --> X[Splunk HEC / Mock SIEM]
```

## Repository roadmap

| Stage | Deliverable | Status |
|---|---|---|
| 1 | Scope, architecture, data-flow and STRIDE threat model | Docs committed |
| 2A | Mosquitto, simulators, authentication and topic ACLs | Committed; local run pending |
| 2B | Lab PKI, MQTT TLS, certificate validation and TLS tests | Pending |
| 2C | MMS subscriber, validation, SQLite storage and replay detection | Code + tests committed; run pending |
| 3 | Hybrid X25519 + ML-KEM-768 envelope with AEAD | Prototype + tests committed; run pending |
| 4 | MMS REST API, hashed-password login, JWT and read-only telemetry query | Code + tests committed; run pending |
| 5 | Private event collector and deterministic alert rules | Code + tests committed; ML alert intake integrated |
| 6 | Synthetic baseline Isolation Forest detector | Code + tests committed; anomaly forwarding implemented |
| 7 | Read-only alert investigator with optional local LLM evidence summary | Code + tests committed; local run pending |
| 8 | SIEM adapter, attack simulations, container hardening and CI security checks | Partial: five test workflows; SIEM/TLS still pending |

## Repository layout

```text
.
├── docs/                  # Architecture, DFD, STRIDE, MQTT lab and test plan
├── meters/                # Synthetic telemetry publisher
├── mqtt/                  # Mosquitto configuration and topic ACLs
├── mms/                   # MQTT subscriber, validation, SQLite persistence and tests
├── crypto/                # Hybrid crypto prototype and tests
├── api/                   # JWT-protected read-only MMS REST API and lab guide
├── security-telemetry/     # Private collector, deterministic rules and tests
├── ai-agent/               # ML detector, alert forwarding, read-only AI investigator
├── siem/                  # Splunk HEC and mock adapters (next stage)
├── scripts/               # Lab helpers
├── docker-compose.yml      # Local isolated lab services
└── .github/workflows/      # Component unit-test workflows
```

## Safety and security principles

- Synthetic meter identities, readings, passwords and keys only.
- Keep tests isolated to systems you own and are authorized to assess.
- Never commit .env files, access tokens, private keys or sensitive customer data.
- AI agent is alert-only: no shell, private-key access, broker ACL modification or meter control.
- Telemetry and log strings are untrusted input, including prompt-injection attempts.
- Cryptographic profiles, ML and AI behavior are prototypes; no FIPS validation or production-readiness claim is made.

## Learning approach

We implement in small steps, explain commands/configurations and validate security outcomes in the Kali Linux lab VM. The focus is cybersecurity, architecture, controls and test evidence—not general-purpose application development.

## References

- [NIST FIPS 203 — ML-KEM](https://csrc.nist.gov/pubs/fips/203/final)
- [NIST FIPS 204 — ML-DSA](https://csrc.nist.gov/pubs/fips/204/final)
- [OASIS MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
- [MITRE ATT&CK](https://attack.mitre.org/)
- [Mosquitto documentation](https://mosquitto.org/documentation/)
