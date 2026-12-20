# Hybrid cryptographic envelope lab

This lab now connects hybrid application cryptography to the simulated MQTT telemetry publisher and MMS subscriber.

## Runtime message flow

1. Meter creates synthetic telemetry JSON.
2. Meter encrypts the JSON for MMS using ephemeral X25519 + ML-KEM-768, HKDF-SHA256 and AES-256-GCM. MQTT topic is authenticated as AEAD associated data.
3. Meter signs the serialized encrypted envelope with both Ed25519 and ML-DSA-65. The signature context binds the MQTT topic.
4. The signed encrypted packet is published to the existing MQTT TLS 1.3 broker.
5. MMS selects the registered meter public keys, verifies both signatures (AND policy), then decrypts with its recipient private keys.
6. MMS validates meter identity/topic/schema and writes accepted data to SQLite. Duplicate meter sequence or message IDs are rejected by the database uniqueness constraints.

## Provision lab keys

From repository root on Kali:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r crypto/requirements.txt
sudo .venv/bin/python scripts/generate-hybrid-mqtt-keys.py
```

The utility creates files under `secrets/pqc/`; private files use mode 0600 and are assigned to the non-root container UIDs (10001 for meters, 10002 for MMS). Public-key files are readable by the relevant containers. These files are ignored by Git. Run the provisioner as root so ownership can be set correctly (the command above uses the virtual environment's Python executable). It creates an MMS public-key file, MMS private-key file, each meter's own signing private-key file, and the MMS meter-signing public-key registry. Do not commit, send, or expose private keys. For this lab, the MMS private key is mounted only into MMS and each meter gets only its own signing key plus the MMS public encryption key.

Key regeneration changes the trusted public keys. Regenerate all related files together and restart the lab. This utility is for initial lab provisioning; it is not a rotation/revocation system.

## Build and run the isolated Docker lab

First ensure the existing MQTT TLS files and `.env` broker credentials have been provisioned per [MQTT TLS lab](../docs/stage-2-mqtt-lab.md), then:

```bash
python scripts/generate-hybrid-mqtt-keys.py
docker compose config
docker compose build meter-001 meter-002 meter-003 mms-subscriber
docker compose up -d
docker compose logs -f mms-subscriber
```

The MMS logs should show a `telemetry_accepted` event indicating hybrid signature verification and decryption. A tampered or unregistered packet should produce `telemetry_rejected`; replayed data should produce `replay_or_duplicate_detected`.

## Tests

```bash
cd crypto
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
```

Tests cover primitives and secure packet round-trip/signature-gate behavior. CI validation and actual Kali Docker runtime exercise are still required before considering the integration fully verified.

## Security notes and limitations

- Hybrid signatures use an AND policy: both Ed25519 and ML-DSA-65 must verify.
- Hybrid key establishment combines X25519 and ML-KEM-768; AEAD uses AES-256-GCM.
- MQTT TLS 1.3 broker certificate verification and per-meter MQTT ACLs remain separate transport/broker controls.
- The key registry and provisioning files are lab trust anchors, not a certificate authority, revocation or secure hardware system.
- Educational prototype, not production cryptographic protocol, TLS replacement, or FIPS validation.
