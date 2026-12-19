# Hybrid IoT PQC Security & Agentic AI

**ABC Smart Energy — simulated smart-meter security lab**

A defensive, educational project exploring hybrid post-quantum cryptography (PQC), MQTT-based telemetry, API security, machine-learning detection, a constrained local AI security agent, and SIEM alerting. The environment is simulated; it does not connect to real utility infrastructure.

## Project objectives

- Simulate smart meters publishing telemetry over MQTT to a Metering Management System (MMS).
- Protect telemetry using a hybrid cryptographic design and authenticated encryption.
- Enforce MQTT TLS, broker authentication, topic ACLs, API authentication/authorization, replay controls, and audit logging.
- Collect security events and detect anomalies with deterministic rules and ML.
- Use a local LLM only to summarize evidence; it is not the authoritative detector.
- Let the AI agent investigate using narrowly scoped, read-only tools and create alerts for a SIEM (Splunk HEC or mock receiver).
- Test security controls through controlled attack simulations and document results.

## System at a glance

```mermaid
flowchart LR
  M[Smart Meter Simulators] -->|MQTT telemetry| B[Mosquitto Broker]
  M -. hybrid payload protection .-> B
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

## Planned data path

1. A simulated meter creates telemetry with meter identity, sequence number, timestamp, and readings.
2. The meter applies application-level protection (design phase) and publishes to its authorized MQTT topic over TLS.
3. Mosquitto authenticates the client and enforces topic ACLs.
4. MMS validates identity, cryptographic integrity, schema, timestamp, and sequence/replay conditions before accepting readings.
5. MMS stores accepted readings. The API exposes only authorized operations to authenticated clients.
6. Broker, MMS, API, crypto-validation, and database audit events are normalized for security detection.
7. Rules and ML generate evidence-backed detections. The agent may query allow-listed read-only context and format an alert.
8. Alerts are sent to Splunk HEC or a local mock receiver for lab validation.

## Security boundaries and safety principles

- No real meters, grid control, or operational utility systems are in scope.
- The agent starts in alert-only mode; it cannot run shell commands, access private keys, change broker ACLs, or issue meter commands.
- Telemetry, logs, and user-supplied text are untrusted input (including prompt-injection attempts).
- Secrets, private keys, certificates with private material, `.env` files, tokens, and real customer data must never be committed.
- Cryptographic choices are experimental implementation baselines, not a claim of FIPS validation or production readiness.

## Repository roadmap

| Stage | Deliverable |
|---|---|
| 1 | Scope, architecture, data-flow and STRIDE threat model |
| 2 | MQTT broker configuration, simulator, and MMS subscriber |
| 3 | Lab PKI and hybrid cryptographic envelope/signature prototypes |
| 4 | MMS REST API, authentication/authorization, and audit events |
| 5 | Event collector, schema, and rule-based detections |
| 6 | Unsupervised anomaly detection, then supervised evaluation |
| 7 | Local LLM integration and read-only AI-agent orchestration |
| 8 | SIEM adapter, attack simulations, Docker hardening, CI security checks |

## Planned repository layout

```text
.
├── docs/                 # Architecture, data flow, threat model, controls, test plan
├── meters/               # Simulated meter and telemetry generator
├── mqtt/                 # Broker config and topic ACLs
├── mms/                  # Subscriber, REST API, data persistence
├── crypto/               # PQC/hybrid prototype, envelope, signatures, PKI
├── security-telemetry/   # Event collector and event schemas
├── ai-agent/             # Rules, ML, LLM adapter, read-only tools, orchestrator
├── siem/                 # Splunk HEC and mock adapters
├── tests/                # Unit, integration, and security tests
├── scripts/              # Safe lab setup and test helpers
├── .github/workflows/     # CI and security scanning
└── docker-compose.yml     # Local container lab (added in staged implementation)
```

## Working method

We will implement this in small increments, explaining each configuration and command, then run it in the Kali Linux VM. Development will focus on security concepts and test evidence rather than teaching general application development.

## Status

**Stage 1 — repository foundation and security design.** Components will be added incrementally after the documentation baseline is reviewed.

## References

- [NIST FIPS 203 — ML-KEM](https://csrc.nist.gov/pubs/fips/203/final)
- [NIST FIPS 204 — ML-DSA](https://csrc.nist.gov/pubs/fips/204/final)
- [OASIS MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
- [MITRE ATT&CK](https://attack.mitre.org/)
- [Mosquitto documentation](https://mosquitto.org/documentation/)
