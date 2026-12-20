# Hybrid Cryptography Integration Strategy — MQTT IoT

## Scope

This strategy describes how to apply hybrid cryptography to the simulated smart-meter → MQTT broker → Metering Management System (MMS) workflow. It is an implementation plan and security review, not a claim that the full end-to-end integration has already been completed or validated.

## Security layers and purpose

| Layer / control | Mechanism | Security property | Current status |
|---|---|---|---|
| Broker transport | MQTT over TLS 1.3; broker certificate issued by lab CA and hostname validation enabled | Protects in-transit MQTT channel; authenticates broker to clients | Configured in repo; local Docker validation pending |
| Broker client access | Per-meter username/password and Mosquitto topic ACL | Client access control and topic-level authorization | Configured |
| Application key establishment | Ephemeral X25519 + recipient ML-KEM-768 | Hybrid shared-secret establishment for payload encryption | Prototype exists in `crypto/hybrid_envelope.py`; not yet wired into meter/MMS runtime |
| Session/data key | HKDF-SHA-256 with protocol labels, salt and context binding | Derives AES key; separates cryptographic purposes | Prototype exists; combiner/context design needs review before integration |
| Payload protection | AES-256-GCM | Payload confidentiality and authenticated integrity | Prototype exists; nonce uniqueness and metadata/AAD binding must be enforced |
| Application sender signature | Ed25519 + ML-DSA-65, both over same canonical envelope/context | Classical + PQ signature validation; establishes sender authenticity only when signing public key is trusted and mapped to meter identity | Signature module added with unit tests; runtime integration pending |
| Replay defense | Message ID, meter ID, sequence, timestamp and persistent receiver state | Rejects duplicate/replayed application messages | Existing MMS DB unique constraints/replay logic; add crypto-envelope identity binding in integration |
| Key identity / trust | Authenticated provisioned public-key registry for lab; PKI/certificates in a later profile | Binds public keys to meter identities | Provisioning design required; not implemented for application keys |

## Recommended end-to-end message flow

1. **Provision identities and keys (out-of-band, trusted setup).**
   - Each meter receives its Ed25519 and ML-DSA-65 signing private keys securely.
   - MMS stores the corresponding signing public keys in a trusted registry keyed by meter ID.
   - MMS owns a recipient X25519 + ML-KEM-768 key pair for payload decryption; meters receive the MMS public keys through an authenticated provisioning path.
   - Never generate long-lived identity keys on every telemetry publish. Never commit private keys, passwords or generated lab secrets.
2. **Build a canonical telemetry record.** Include meter ID, unique message ID, sequence number, UTC timestamp, MQTT topic, profile/version and synthetic reading. Define deterministic serialization (e.g. canonical JSON or a documented byte encoding).
3. **Encrypt for MMS.** Meter uses MMS recipient public keys: ephemeral X25519 agreement plus ML-KEM-768 encapsulation. Combine both secrets with a specified, reviewed KDF construction and protocol/transcript labels; derive a fresh AES-256-GCM key. Use a fresh 96-bit nonce per key. Authenticate topic, meter ID, message ID, sequence, timestamp and crypto profile as AAD. MMS private key only decrypts.
4. **Sign the complete protected envelope.** Ed25519 and ML-DSA-65 sign the same canonical bytes covering the ciphertext and all security-relevant metadata, plus a domain-separated context containing the MQTT topic. The signatures must not be detached from the meter identity/profile context.
5. **Publish over MQTT TLS 1.3.** Existing broker TLS, meter credentials and topic ACL remain enabled; application-layer encryption/signatures supplement rather than replace transport security.
6. **MMS validates before accepting data.** Resolve the trusted public-key entry by meter ID; check profile and size limits; verify BOTH signatures (AND policy); validate topic-to-meter binding and schema; decrypt and AES-GCM authenticate; check timestamp window, message ID and sequence/replay state; persist only after all checks pass. Invalid events are rejected and logged without exposing secrets.
7. **Rotate/revoke keys and audit.** Version key IDs in envelopes; maintain activation/retirement times; revoke a meter's key mapping when compromised; securely rotate encryption and signing keys; audit key lifecycle operations.

## Certificates: what is and is not used

- The existing lab CA and broker certificate are used for **TLS broker identity**. This is transport-level trust.
- MQTT username/password and ACLs control which meter can connect and publish to which topic.
- Application-level Ed25519/ML-DSA-65 signatures require a trusted meter-signing public key mapped to the meter identity. For the first isolated lab, an authenticated, pinned key registry can demonstrate this without a separate certificate authority.
- Certificates are recommended when expanding the identity provisioning model. A certificate must bind the meter identity to the signing public key and be validated for issuer, validity, intended usage and revocation policy.
- The current broker TLS certificate is not a post-quantum certificate. Do not describe the TLS handshake as PQ/hybrid unless the actual TLS implementation and negotiated cipher/key exchange are verified to support it. The application-level ML-KEM/ML-DSA profile is a separate layer.

## Review findings / changes required for complete runtime integration

1. Existing envelope crypto is a standalone prototype; simulator currently publishes plaintext JSON and MMS subscriber parses plaintext. Wire encryption/signing in the publisher and verification/decryption in MMS.
2. Add authenticated key provisioning and key IDs. Public keys cannot be trusted merely because they arrive inside the MQTT payload.
3. Specify canonical serialization and sign all ciphertext plus metadata, binding the signature to the meter ID and MQTT topic.
4. Revisit the hybrid secret combiner: use a documented, cryptographically reviewed combiner with unambiguous input encoding, labels and transcript/context binding. Do not assume concatenation alone establishes a formal hybrid security guarantee.
5. Enforce AES-GCM nonce uniqueness for every encryption key; avoid reusing a derived key/nonce pair. Define rekey and key-compromise procedures.
6. Add end-to-end integration tests for success, wrong key/identity, signature tampering, ciphertext tampering, AAD/topic mismatch, replay, invalid timestamp, malformed/oversized envelope, and key rotation.
7. Benchmark payload overhead and latency for the IoT use case; ML-KEM and ML-DSA message/key/signature sizes affect constrained devices and MQTT packet sizes.
8. Keep TLS 1.3, broker authentication, ACLs, network isolation, API JWT controls and audit monitoring. These address different threat surfaces and are not replaced by application crypto.

## Implementation phases

- **Phase A — signature primitive:** Ed25519 + ML-DSA-65 hybrid signature API and unit tests (implemented in this commit; CI/local execution still to be confirmed).
- **Phase B — message envelope profile:** define canonical message format, identity/key IDs, topic/context AAD and reviewed KDF combiner.
- **Phase C — MQTT runtime integration:** meter encrypts and signs; MMS verifies signatures, decrypts, validates and replay-checks before DB insert.
- **Phase D — PKI/key lifecycle:** application signing-key certificates or secure key registry, rotation/revocation, protected key storage.
- **Phase E — end-to-end lab validation:** Docker Compose in Kali, negative tests, MQTT packet/latency measurements, CI and security scan evidence.

## Security caveat

This is a research/learning prototype. Library support for standardized algorithms does not imply FIPS validation, production readiness, formal protocol analysis, secure hardware key storage or PQ-secure TLS. The implementation must be tested and reviewed before making such claims.
