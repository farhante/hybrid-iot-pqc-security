# Hybrid cryptographic envelope lab

This is an educational PQ/T hybrid application-cryptography profile integrated with the simulated MQTT meter publisher and MMS subscriber. PQ/T means traditional + post-quantum asymmetric components are used together; it does not imply the whole stack or TLS handshake is post-quantum.

## Runtime message flow
1. Meter builds canonical synthetic telemetry JSON.
2. Meter uses ephemeral X25519 and ML-KEM-768 for two component secrets. Framed component inputs are fed to HKDF-SHA256 with a profile label and MQTT-topic context.
3. AES-256-GCM encrypts telemetry; topic is AAD.
4. Ed25519 and ML-DSA-65 both sign the canonical encrypted envelope, bound to topic context; MMS enforces an AND policy.
5. Packet is transported over the existing MQTT TLS 1.3 connection.
6. MMS verifies both signatures, requires the envelope AAD to match the independently expected topic, decrypts/authenticates, checks decrypted identity, validates schema and timestamp freshness, and stores. Database constraints reject duplicate IDs/sequences.

## Provision lab keys
From repository root on Kali:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r crypto/requirements.txt
sudo .venv/bin/python scripts/generate-hybrid-mqtt-keys.py
```
Key files are generated under `secrets/pqc/`, ignored by Git. Private keys are chmod 0600 and assigned to container UIDs by the root-run lab provisioner. Never commit, send or expose private keys. Provisioning is for initial isolated lab setup only; it does not implement rotation, revocation or a PKI.

## Build and run
After MQTT TLS certificates and local credentials are provisioned as documented:
```bash
docker compose config
docker compose build meter-001 meter-002 meter-003 mms-subscriber
docker compose up -d
docker compose logs -f mms-subscriber
```
Inspect acceptance, rejection and duplicate/replay events. Run tests from repository root with the project test helper or install component requirements and run pytest.

## Changes and security limitations
- Receiver-side expected-AAD comparison prevents relying solely on AAD echoed in the received envelope.
- HKDF inputs use length framing and bind a versioned profile label/context. This remains a prototype combiner and has not received independent cryptographic review; no formal/NIST approval claim.
- MMS timestamp freshness policy is five minutes maximum age and 60 seconds future skew; synchronized clocks are a prerequisite.
- Hybrid signatures use AND verification: Ed25519 AND ML-DSA-65.
- TLS 1.3 broker verification and per-meter ACLs remain separate transport/access controls. This lab does not assert PQ TLS.
- Key registry files are lab trust anchors, not certificate issuance, rotation, revocation or secure hardware.
- Educational prototype; not a standardized protocol, FIPS validation, production-readiness claim or TLS replacement.
