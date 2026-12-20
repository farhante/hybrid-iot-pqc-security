# Hybrid cryptographic envelope lab

This lab prototype demonstrates **hybrid key establishment** for synthetic smart-meter payloads:

1. Sender performs ephemeral X25519 key agreement with the recipient.
2. Sender encapsulates a secret using the recipient's ML-KEM-768 public key (NIST FIPS 203).
3. HKDF-SHA256 derives a 256-bit key from both shared secrets.
4. AES-256-GCM encrypts and authenticates the payload, optionally binding MQTT topic/context as AAD.
5. Recipient decapsulates ML-KEM and performs X25519 exchange, derives the same key and authenticates/decrypts.
6. The separate hybrid-signature module uses Ed25519 + ML-DSA-65 to sign and verify a domain-separated message/context. Verification requires both signatures to validate (AND policy).

## Run tests in an isolated Python virtual environment

```bash
cd crypto
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pytest -v
```

## Important limitations

- Educational prototype, not production cryptographic protocol or TLS replacement.
- Application-level Ed25519 + ML-DSA-65 signature primitives and unit tests are now added. Runtime MQTT integration, application-key provisioning, rotation, revocation, secure storage, identity binding, and application-signing certificate validation are not yet implemented.
- Recipient private keys must be stored securely and never committed.
- Envelope metadata and recipient public keys require authenticated identity management in later stages.
- Unit tests are wired into the crypto GitHub Actions workflow; local Kali/Docker end-to-end validation remains pending.

See [Hybrid Cryptography Integration Strategy](../docs/hybrid-crypto-integration-strategy.md) for the recommended MQTT message flow, key provisioning, certificate roles, gaps and validation plan.
