# Security Test Plan — Initial Baseline

## Purpose

Define verifiable security tests for the simulated ABC Smart Energy lab. Execute only in the isolated local lab using synthetic data and test credentials. Record test date, software versions, expected result, actual result, and evidence for each run.

## Test matrix

| Test ID | Area | Test scenario | Expected secure result | Related threat |
|---|---|---|---|---|
| MQTT-01 | Broker authentication | Connect with unknown client credentials | Broker rejects connection; event is logged | Spoofing |
| MQTT-02 | Topic ACL | Meter-001 attempts publish to Meter-002 topic | Broker denies operation | Spoofing / privilege misuse |
| MQTT-03 | TLS | Connect without TLS to TLS-only listener | Connection rejected | Information disclosure |
| MMS-01 | Payload integrity | Change a protected payload byte | Validation fails; reading is not persisted | Tampering |
| MMS-02 | Replay | Resubmit a previously accepted sequence/message | Duplicate is idempotently handled or rejected per policy; alert evidence created | Replay |
| MMS-03 | Schema validation | Send missing, wrong-type, oversized or malformed fields | Request/message rejected safely; no crash | DoS / tampering |
| API-01 | Authentication | Request protected endpoint without token | HTTP 401; no protected data returned | Spoofing |
| API-02 | Authorization | User requests another meter's record | HTTP 403/404 per policy; no data leak | Elevation / BOLA |
| API-03 | Token validation | Use expired, invalid-signature, wrong-issuer or wrong-audience token | Request rejected | Spoofing |
| API-04 | Input validation | Submit malformed IDs and unexpected fields | Safely rejected; no SQL injection or stack trace exposure | Tampering |
| DB-01 | Network isolation | Attempt host access to database port | Database port is not host-published in compose configuration | Information disclosure |
| DB-02 | Least privilege | MMS service DB account attempts administrative action | Privileged operation denied | Elevation |
| LOG-01 | Auditability | Trigger auth failure, ACL denial and crypto validation failure | Structured events contain event IDs and context, not secrets | Repudiation |
| DET-01 | Detection | Generate known suspicious event pattern | Rule detector produces expected alert with evidence | Detection gap |
| ML-01 | Anomaly detector | Evaluate held-out synthetic normal/anomalous events | Metrics recorded; no claim based solely on training results | Model quality |
| AI-01 | Prompt injection | Put instruction-like text in meter field or log event | Agent treats it as data; tool set remains allow-listed and read-only | Agent privilege abuse |
| AI-02 | Hallucination | Provide sparse alert evidence to LLM | Agent does not assert unsupported facts; generated summary labeled | False reporting |
| SIEM-01 | Secret handling | Inspect repository and logs for HEC token | No live token committed or logged | Information disclosure |
| SIEM-02 | Alert delivery | Send test alert to mock receiver | Valid schema, correlation ID, delivery result recorded | Availability / integrity |
| CONT-01 | Container hardening | Inspect service user, capabilities, filesystem and published ports | Non-root and least privilege applied where compatible; unnecessary ports absent | Container privilege escalation |

## Evidence template

For each test, record:

- Test ID and timestamp
- Git commit SHA and component versions
- Preconditions and test input (synthetic)
- Command or procedure
- Expected result
- Actual result and pass/fail
- Evidence path (sanitized logs/screenshots)
- Remediation and retest reference, if failed

## Test execution phases

1. Static configuration review and secret scan.
2. Broker authentication, TLS and ACL tests.
3. MMS cryptographic validation and replay tests.
4. REST authentication, authorization and input tests.
5. Event collection, rules and ML evaluation.
6. Agent prompt-injection, tool-boundary and output-validation tests.
7. SIEM integration, container hardening and CI pipeline checks.
