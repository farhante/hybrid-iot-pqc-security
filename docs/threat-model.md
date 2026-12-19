# Initial Threat Model — STRIDE

## Scope and method

Threat modeling begins during design and is revisited as implementation changes. This initial model uses the architecture and DFD in this repository. We identify assets, trust boundaries, threats, risks, and candidate controls; later tests will validate controls.

## Assets

- Meter identity and device signing keys.
- Hybrid key-establishment material and payload encryption keys.
- Telemetry confidentiality, integrity, freshness and availability.
- MQTT broker credentials, TLS certificates and ACL configuration.
- MMS API tokens, authorization policy and database contents.
- Security event integrity, detection models, agent tool permissions and SIEM credentials.
- Alert accuracy, provenance and auditability.

## STRIDE table

| Element / boundary | STRIDE threat | Example in lab | Candidate controls / test |
|---|---|---|---|
| Meter identity | Spoofing | Attacker publishes as METER-001 | Unique broker client credentials; identity binding in signed payload; test unauthorized client |
| Telemetry | Tampering | Alter reading or protected ciphertext | AEAD integrity and signature verification; tamper test |
| MQTT delivery | Repudiation | Meter denies publishing suspicious event | Correlation IDs, sequence numbers, broker and MMS audit logs |
| Payload / DB | Information disclosure | Unauthorized subscriber or DB port exposure | TLS, MQTT ACL, private Docker network, no host DB port, access tests |
| Broker/MMS | Denial of service | Excess publish rate or malformed payload | Broker limits, API rate limit, schema/size bounds, resource limits, alert test |
| API | Elevation of privilege | User accesses another meter's data (BOLA) | Object-level authorization; negative authorization tests |
| API token | Spoofing / elevation | Forged, expired, wrong-audience or wrong-role JWT | Signature, issuer/audience/time validation; test invalid tokens and scopes |
| Crypto negotiation | Tampering / downgrade | Select weaker or unbound algorithm | Explicit suite policy, transcript/context binding, reject downgrade test |
| Sequence/replay | Tampering | Re-send previously accepted telemetry | Persistent sequence state, timestamp window, idempotent handling; replay test |
| AI agent | Elevation / prompt injection | Telemetry field instructs agent to call tools | Treat input as data, allow-listed read-only tools, strict schemas, injection test |
| ML pipeline | Tampering / poisoning | Corrupt training data or labels | Dataset provenance, split discipline, review, versioned artifacts and metrics |
| SIEM integration | Information disclosure | HEC token leaked in repository/log | Secret manager or environment injection, redaction, secret scanning |
| Containers | Elevation | Compromised service escapes privileges | Non-root, dropped capabilities, read-only FS where feasible, image scanning |

## Initial risk register

Qualitative rating is provisional; likelihood and impact will be revised after test evidence.

| ID | Risk | Initial level | Mitigation / acceptance evidence |
|---|---|---|---|
| R-01 | Meter spoofing or identity confusion | High | Authenticated client IDs, signed identity binding; negative test |
| R-02 | Telemetry replay/duplicate mishandling | High | Sequence window and idempotency; replay suite |
| R-03 | API BOLA / broken authorization | High | Per-meter authorization; cross-user access tests |
| R-04 | PQC integration errors or misleading security claim | High | Reviewed protocol binding, known library, test vectors; label prototype and no FIPS validation claim |
| R-05 | AI prompt injection from telemetry/logs | High | Read-only tools, evidence grounding, input isolation; adversarial test |
| R-06 | LLM hallucinated alert details | Medium | Only quote retrieved evidence; schema validation; output marked generated |
| R-07 | Secrets committed to GitHub | High | `.gitignore`, secret scanning, synthetic credentials only |
| R-08 | Detection false positives/false negatives | Medium | Baseline dataset, metrics, threshold review, rule+ML comparison |
| R-09 | Service ports unnecessarily host-published | Medium | Compose port review and container-network tests |
| R-10 | SIEM token exposure or alert delivery loss | Medium | Secret injection, TLS, retry/dedup and mock receiver tests |

## Attack tree: compromise telemetry acceptance

```mermaid
flowchart TD
  G[Goal: Cause MMS to accept false telemetry]
  G --> A[Impersonate meter identity]
  G --> B[Tamper with a valid message]
  G --> C[Replay previously accepted message]
  G --> D[Exploit MMS validation/API]
  A --> A1[Obtain or misuse client credentials]
  A --> A2[Bypass identity-to-key binding]
  B --> B1[Modify payload without detection]
  B --> B2[Exploit weak crypto/context binding]
  C --> C1[Reuse message sequence or timestamp]
  D --> D1[Send malformed schema]
  D --> D2[Abuse authorization or parsing]
```

## Review cadence

Revisit this threat model after each component is added, after a new trust boundary or data flow appears, and after a security test reveals a control gap. Threat model updates should be recorded alongside code/configuration changes.
