# Hybrid Cryptography Integration Strategy — MQTT IoT

## Scope and terminology
This lab studies a PQ/T (traditional + post-quantum) hybrid application-layer profile for simulated smart-meter telemetry. “Hybrid” here means that both a traditional and a post-quantum asymmetric component contribute to key establishment, and the signature profile requires both traditional and PQ signatures. This is an educational profile, not a NIST-defined protocol or a production deployment.

## Components and security roles
| Layer | Mechanism | Purpose / status |
|---|---|---|
| MQTT transport | TLS 1.3 with CA and hostname verification | Broker transport protection; this configured TLS profile is not asserted to be PQ TLS |
| Broker access | Credentials and per-meter ACLs | Connect/publish authorization |
| Hybrid key establishment | Ephemeral X25519 + ML-KEM-768 | Both shared secrets contribute to derived content key |
| KDF | HKDF-SHA-256, framed secret inputs, profile label and AAD context | Key derivation prototype; combiner needs independent cryptographic review |
| Payload AEAD | AES-256-GCM with 96-bit random nonce | Confidentiality and ciphertext integrity |
| Hybrid signatures | Ed25519 + ML-DSA-65; AND verification policy | Dual signature prototype; trust depends on registry binding |
| Context binding | MQTT topic supplied as expected AAD and signature context | Receiver compares AAD to independently expected topic |
| Freshness | MMS timestamp window (5 minutes old, 60 seconds future skew) | Reject stale/future telemetry; receiver clock must be synchronized |
| Replay/duplicates | Unique message ID and meter/sequence DB constraints | Persistent duplicate defense; sequence-window policy can be strengthened |
| Key trust | Provisioned local key files / MMS signer registry | Isolated lab trust anchors; not PKI, revocation, HSM or lifecycle management |

## End-to-end flow
1. Provision meter signing identities and MMS recipient keys through a trusted, out-of-band lab setup. Private keys are never embedded in source or packet.
2. Meter serializes telemetry as deterministic JSON (sorted keys, compact separators, UTF-8).
3. Meter encrypts payload for MMS using ephemeral X25519 agreement and ML-KEM-768 encapsulation. The length-framed component secrets feed HKDF-SHA256 with a profile label and topic context; AES-256-GCM authenticates the topic as AAD.
4. Meter signs the canonical serialized envelope with Ed25519 and ML-DSA-65. MMS must validate both signatures against registered meter keys.
5. Packet travels through MQTT TLS 1.3 and broker ACL controls.
6. MMS validates packet structure, registered signer, signatures, topic/context binding, decrypts/authenticates, checks decrypted meter identity and payload schema, enforces timestamp freshness, then persists. DB uniqueness rejects duplicates.
7. Rotation, revocation and key-ID lifecycle remain future work.

## Current implementation and review notes
- Publisher and subscriber application crypto integration exists on the feature branch.
- Envelope decrypt now requires caller-provided expected AAD and compares it to envelope AAD before decrypting. KDF input component secrets are length-framed and protocol/context labels are bound in HKDF info.
- MMS validation now rejects timestamps older than five minutes and more than 60 seconds in the future.
- Tests were added for incorrect expected AAD, tampered envelope AAD, stale timestamps and future timestamps.
- These coding changes do not establish formal hybrid security. The concatenated/framed-secret HKDF construction still requires cryptographic review against the intended security model; do not call it NIST-approved.
- CI and Docker end-to-end execution must be observed after the branch updates. Runtime validation, synchronized-clock behavior, sequence-state robustness, key lifecycle, and packet-size/latency benchmarking remain open.

## Test cases required for release candidate
Success round trip; wrong classical/PQ recipient key; invalid/tampered Ed25519 or ML-DSA signature; ciphertext tampering; expected-topic/AAD mismatch; wrong meter/topic mapping; stale/future timestamp; replay and duplicate sequence/message ID; malformed base64 and oversized packet; key rotation/revocation; nonce/key lifecycle review; benchmark payload overhead and latency.

## Security caveat
Research/learning prototype only. Not a standardized hybrid protocol, FIPS-validated implementation, production KMS, secure hardware key storage, formal analysis, or PQ-secure TLS assertion. NIST FIPS 203/204 standardize ML-KEM and ML-DSA primitives, not this full application protocol.
