# Hybrid cryptographic envelope lab

This lab prototype demonstrates **hybrid key establishment** for synthetic smart-meter payloads:

1. Sender performs ephemeral X25519 key agreement with the recipient.
2. Sender encapsulates a secret using the recipient's ML-KEM-768 public key (NIST FIPS 203).
3. HKDF-SHA256 derives a 256-bit key from both shared secrets.
4. AES-256-GCM encrypts and authenticates the payload, optionally binding MQTT topic/context as AAD.
5. Recipient decapsulates ML-KEM and performs X25519 exchange, derives the same key and authenticates/decrypts.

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
- No key provisioning, rotation, revocation, secure storage, identity binding, signatures, or certificate validation is implemented yet.
- Recipient private keys must be stored securely and never committed.
- Envelope metadata and recipient public keys require authenticated identity management in later stages.
- The test suite has been authored but has not yet been executed in the Kali VM.
