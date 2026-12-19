# Hybrid IoT PQC Security & Agentic AI

**ABC Smart Energy — simulated smart-meter security lab**

A defensive, educational project exploring hybrid post-quantum cryptography (PQC), MQTT telemetry, API security, machine-learning detection, a constrained local AI security agent, and SIEM alerting. All meters and data are simulated; this lab does not connect to real utility infrastructure.

## Objectives

- Simulate smart meters publishing telemetry to a Metering Management System (MMS) over MQTT.
- Prototype hybrid cryptographic protection and authenticated encryption.
- Apply MQTT broker authentication and per-meter topic ACLs; transport TLS remains a planned stage.
- Apply API authentication/authorization, replay controls and audit logging.
- Detect suspicious events with deterministic rules and an Isolation Forest model trained on synthetic data.
- Use a local LLM only to summarize evidence; it is not the authoritative detector.
- Keep the AI agent restricted to allow-listed, read-only investigation tools and alert-only actions.
- Validate controls using isolated, controlled attack simulations.

## Current implementation status

**Committed on GitHub:** Stage 1 docs; Stage 2A MQTT authentication, per-meter ACLs and simulator; Stage 2C MMS subscriber with schema/range checks, SQLite persistence and replay detection; Stage 3 hybrid X25519 + ML-KEM-768 envelope prototype using HKDF-SHA256 and AES-256-GCM; Stage 4 read-only MMS REST API with hashed-password login and short-lived JWT; Stage 5 private security event collector with deterministic rules; Stage 6 synthetic baseline Isolation Forest detector behind an internal token-authenticated endpoint. Unit tests and GitHub Actions workflows are present for crypto, MMS, API, collector and detector.

**Not yet validated locally:** Docker images have not yet been built/run in Kali. Actions run status still needs review. The event collector is not yet automatically wired to emitters or detector, the AI investigation agent and SIEM integration remain outstanding. MQTT TLS remains outstanding. API lab port is HTTP loopback only; do not expose it. Crypto and ML are educational prototypes only.

Guides: [MQTT lab](docs/stage-2-mqtt-lab.md), [Hybrid crypto lab](crypto/README.md), [MMS API lab](api/README.md), [Security event collector lab](security-telemetry/README.md), [ML detector lab](ai-agent/README.md).

## System at a glance

```mermaid
flowchart LR
  M[Smart Meter Simulators] -->|MQTT telemetry| B[Mosquitto Broker]
  B -->|authorized subscription| S[MMS Subscriber / Validation]
  S --> D[(SQLite Meter Data Store)]
  U[Admin / SOC Client] -->|REST + JWT - local HTTP lab only| A[MMS API]
  A --> D
  B --> C[Private Security Event Collector]
  S --> C
  A --> C
  C --> R[Deterministic Rules - ML detector service]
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
| 2C | MMS subscriber, validation, SQLite storage and replay detection | Code + tests committed; run pending |
| 3 | Hybrid X25519 + ML-KEM-768 envelope with AEAD | Prototype + tests committed; run pending |
| 4 | MMS REST API, hashed-password login, JWT and read-only telemetry query | Code + tests committed; run pending |
| 5 | Private event collector and deterministic alert rules | Code + tests committed; event forwarding pending |
| 6 | Synthetic baseline Isolation Forest detector | Code + tests committed; data pipeline integration pending |
| 7 | Local LLM integration and read-only AI-agent orchestration | Pending |
| 8 | SIEM adapter, attack simulations, container hardening and CI security checks | Partial: five test workflows |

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
├── ai-agent/               # Synthetic ML detector, internal service and tests
├── siem/                  # Splunk HEC and mock adapters (next stages)
├── scripts/               # Lab helpers
├── docker-compose.yml      # Local isolated MQTT + MMS + API + collector + detector lab
└── .github/workflows/      # Component test workflows
```

## Safety and security principles

- Synthetic meter identities, readings, passwords and keys only.
- Keep tests isolated to systems you own and are authorized to assess.
- Never commit .env files, access tokens, private keys or sensitive customer data.
- AI agent begins alert-only: no shell, private-key access, broker ACL modification or meter control.
- Telemetry and log strings are untrusted input, including prompt-injection attempts.
- Cryptographic profiles and ML are prototypes; no FIPS validation or production-readiness claim is made.

## Learning approach

We implement in small steps, explain commands/configurations and validate security outcomes in the Kali Linux lab VM. The focus is cybersecurity, architecture, controls and test evidence—not general-purpose application development.

## References

- [NIST FIPS 203 — ML-KEM](https://csrc.nist.gov/pubs/fips/203/final)
- [NIST FIPS 204 — ML-DSA](https://csrc.nist.gov/pubs/fips/204/final)
- [OASIS MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
- [MITRE ATT&CK](https://attack.mitre.org/)
- [Mosquitto documentation](https://mosquitto.org/documentation/)
