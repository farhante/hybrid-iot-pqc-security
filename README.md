# Hybrid IoT PQC Security & Agentic AI

**ABC Smart Energy — simulated smart-meter security lab**

A defensive, educational project exploring hybrid post-quantum cryptography (PQC), MQTT telemetry, API security, machine-learning detection, a constrained local AI security agent, and SIEM alerting. All meters and data are simulated; this lab does not connect to real utility infrastructure.

## Objectives

- Simulate smart meters publishing telemetry to a Metering Management System (MMS) over MQTT.
- Prototype hybrid post-quantum + classical cryptographic protection and authenticated encryption.
- Apply MQTT TLS 1.3, broker authentication and per-meter topic ACLs.
- Apply API authentication/authorization, replay controls and audit logging.
- Detect suspicious events with deterministic rules and an Isolation Forest model trained on synthetic data.
- Use an optional local LLM only to summarize evidence; it is not the authoritative detector.
- Keep the AI agent restricted to allow-listed, read-only investigation tools and alert-only actions.
- Validate controls using isolated, controlled attack simulations.

## Current implementation status

**Committed on GitHub:** Stage 1 docs; Stage 2 MQTT authentication, per-meter ACLs and simulators with TLS 1.3 CA/broker certificate setup; Stage 2C MMS subscriber with schema/range checks, SQLite persistence and replay detection; Stage 3 hybrid X25519 + ML-KEM-768 envelope prototype with HKDF-SHA256 and AES-256-GCM; Stage 3A Ed25519 + ML-DSA-65 signature primitive, tests, and MQTT runtime publisher/subscriber integration; recent hardening adds expected-topic AAD comparison, length-framed HKDF inputs/context, and MMS timestamp freshness checks (GitHub Actions checks queued; Kali Docker validation pending); Stage 4 read-only MMS REST API with hashed-password login and short-lived JWT; Stage 5 private security event collector and deterministic rules; Stage 6 synthetic baseline Isolation Forest detector with anomaly forwarding to collector; Stage 7 read-only AI investigator with optional local LLM evidence summary; Stage 8 private SIEM adapter with local mock storage and optional Splunk HEC forwarding. Eight GitHub Actions workflows are authored: six component unit-test workflows (crypto, MMS, API, collector, detector/agent and SIEM), a Python/shell/Compose configuration-validation workflow, and a unified all-component test suite.

**Not yet validated locally:** Docker images have not yet been built/run in Kali, and the unified all-component test suite and configuration-validation workflow have passed on GitHub Actions. The Docker Compose stack has not yet been built or exercised in the Kali VM. ML anomaly detections, MMS rejection/replay alerts, and API authentication/unauthorized alerts are wired to the collector and SIEM adapter. Successful telemetry is not forwarded as a security event. Splunk HEC and local LLM are optional operator-configured integrations. API lab port is HTTP loopback only; do not expose it. Crypto, ML and agent behavior are educational prototypes.

Guides: [Hybrid crypto integration strategy](docs/hybrid-crypto-integration-strategy.md), [MQTT TLS lab](docs/stage-2-mqtt-lab.md), [Hybrid crypto lab](crypto/README.md), [MMS API lab](api/README.md), [Security event collector lab](security-telemetry/README.md), [ML detector lab](ai-agent/README.md), [AI investigator guide](ai-agent/agent-README.md), [SIEM adapter lab](siem/README.md).

## System at a glance

```mermaid
flowchart LR
  M[Smart Meter Simulators] -->|Hybrid encrypted + signed telemetry over MQTT TLS 1.3| B[Mosquitto Broker]
  B -->|authorized subscription| S[MMS Signature Verification / Decryption / Validation]
  S --> D[(SQLite Meter Data Store)]
  U[Admin / SOC Client] -->|REST + JWT - local HTTP lab only| A[MMS API]
  A --> D
  S -. planned event forwarding .-> C[Private Security Event Collector]
  A -. planned event forwarding .-> C
  R[Isolation Forest + range rules] -->|anomaly alert| C
  C -->|read-only alert fetch| G[AI Security Investigator]
  G -->|evidence summary only| L[Optional Local LLM]
  C -->|normalized alert| H[Private SIEM Adapter]
  H -->|optional HEC| X[Splunk or local mock]
```

## Repository roadmap

| Stage | Deliverable | Status |
|---|---|---|
| 1 | Scope, architecture, data-flow and STRIDE threat model | Docs committed |
| 2A/2B | Mosquitto, simulators, auth/ACL and TLS 1.3 certificate validation | Code/config/docs committed; local run pending |
| 2C | MMS subscriber, validation, SQLite storage and replay detection | Code + tests committed; run pending |
| 3 | Hybrid X25519 + ML-KEM-768 envelope with AEAD | Prototype + tests committed; run pending |
| 3A | Ed25519 + ML-DSA-65 signatures applied to encrypted MQTT telemetry; MMS verifies before decrypting/storing | Runtime integration on feature branch; CI + Kali Docker validation pending |
| 4 | MMS REST API, hashed-password login, JWT and read-only telemetry query | Code + tests committed; run pending |
| 5 | Private event collector and deterministic alert rules | Code + tests committed; ML alert intake integrated |
| 6 | Synthetic baseline Isolation Forest detector | Code + tests committed; anomaly forwarding implemented |
| 7 | Read-only alert investigator with optional local LLM evidence summary | Code + tests committed; local run pending |
| 8 | SIEM adapter, optional Splunk HEC, attack simulations, container hardening and CI security checks | SIEM adapter + tests committed; HEC/local validation pending |

## Repository layout

```text
.
├── docs/                  # Architecture, DFD, STRIDE and lab guides
├── meters/                # Synthetic telemetry publisher
├── mqtt/                  # Mosquitto TLS configuration and topic ACLs
├── mms/                   # MQTT subscriber, validation, SQLite persistence and tests
├── crypto/                # Hybrid crypto prototype and tests
├── api/                   # JWT-protected read-only MMS REST API and lab guide
├── security-telemetry/     # Private collector, deterministic rules and tests
├── ai-agent/               # ML detector, alert forwarding and read-only AI investigator
├── siem/                  # Local mock and optional Splunk HEC adapter
├── scripts/               # MQTT credentials and TLS certificate generation
├── docker-compose.yml      # Local isolated lab stack
└── .github/workflows/      # Component test workflows
```

## Safety and security principles

- Synthetic meter identities, readings, passwords and keys only.
- Keep tests isolated to systems you own and are authorized to assess.
- Never commit .env files, access tokens, private keys or sensitive customer data.
- AI agent is alert-only: no shell, private-key access, broker ACL modification or meter control.
- Telemetry and log strings are untrusted input, including prompt-injection attempts.
- Cryptographic profiles, ML and AI behavior are prototypes; no FIPS validation or production-readiness claim is made.

## Hybrid MQTT cryptography integration

The integration branch wires the meter publisher and MMS subscriber to a PQ/T hybrid application profile: X25519 + ML-KEM-768 key establishment, HKDF-SHA256, AES-256-GCM encryption, and Ed25519 + ML-DSA-65 signatures (both signatures must validate). The receiver compares the envelope AAD to the independently expected MQTT topic, and MMS enforces a 5-minute timestamp age limit with 60-second future skew. The HKDF combiner remains a prototype requiring independent cryptographic review; no NIST approval or formal hybrid security claim is made. MQTT TLS 1.3 remains transport protection and is not asserted to be PQ TLS. Application key files are locally provisioned and ignored by Git.

Provision the lab keys from repository root after installing `crypto/requirements.txt`:

```bash
sudo .venv/bin/python scripts/generate-hybrid-mqtt-keys.py
```

Read [crypto runtime integration instructions](crypto/README.md) for provisioning, compose build/start, key handling, and validation details. The feature branch has not yet been validated by running the Docker stack in Kali.

## Run unit tests locally\n\nFrom Kali Linux, run the unified test helper (it creates an ignored Python virtual environment and installs each component's pinned requirements):\n\n```bash\nchmod +x scripts/run-unit-tests.sh\n./scripts/run-unit-tests.sh\n```\n\nThe test suite is code-level only; it does not substitute for building and exercising the Docker Compose lab.\n\n## Learning approach

We implement in small steps, explain commands/configurations and validate security outcomes in the Kali Linux lab VM. The focus is cybersecurity, architecture, controls and test evidence—not general-purpose application development.

## References

- [NIST FIPS 203 — ML-KEM](https://csrc.nist.gov/pubs/fips/203/final)
- [NIST FIPS 204 — ML-DSA](https://csrc.nist.gov/pubs/fips/204/final)
- [OASIS MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
- [OWASP API Security Top 10](https://owasp.org/www-project-api-security/)
- [MITRE ATT&CK](https://attack.mitre.org/)
- [Mosquitto documentation](https://mosquitto.org/documentation/)
