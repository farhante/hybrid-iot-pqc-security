# Stage 2 — MQTT TLS Smart-Meter Lab

## Objectives

- Run Mosquitto and three simulated meter publishers inside a private Docker bridge.
- Authenticate MQTT users and apply per-meter topic ACLs.
- Use **MQTT over TLS 1.3 on port 8883** with certificate-chain and broker-hostname validation.
- Keep the broker and API host port bindings on loopback only.
- Validate permitted telemetry and prove cross-meter topic writes are denied.
- MMS subscriber validates payloads, persists records to SQLite and detects duplicate/replayed message IDs or sequences.

## Prerequisites

Docker Engine and Docker Compose plugin running on Kali Linux. Run all commands from the repository root.

## Step 1 — Configure local credentials

```bash
cp .env.example .env
nano .env
```

Replace the four MQTT password placeholders with unique strong values. Set all API, collector, detector, investigator and SIEM adapter secrets to unique random values (at least 32 characters each). Keep `.env` local and never commit it.

Generate API JWT secret and the service tokens using Python's cryptographic random generator; run once per secret and paste each output into its matching field:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Create an admin password hash without echoing the plaintext password:

```bash
python3 -m venv .venv-api
source .venv-api/bin/activate
pip install -r api/requirements.txt
python3 -c "from getpass import getpass; from werkzeug.security import generate_password_hash; print(generate_password_hash(getpass('Admin password: ')))"
```

Paste the hash into `ADMIN_PASSWORD_HASH`. The optional `SPLUNK_HEC_URL`, `SPLUNK_HEC_TOKEN` and `LOCAL_LLM_URL` can remain blank to use local mock SIEM and deterministic AI summaries.

## Step 2 — Generate local broker TLS certificates

```bash
chmod +x scripts/generate-mqtt-certs.sh
./scripts/generate-mqtt-certs.sh
```

This creates a local CA and broker certificate/private key under ignored `secrets/pki/`. The server certificate SAN includes `DNS:broker` and `IP:127.0.0.1`. The key and CA are lab-only; never commit or share them. If these files already exist, the script refuses to overwrite them.

## Step 3 — Create the Mosquitto password database

```bash
chmod +x scripts/create-mqtt-passwords.sh
./scripts/create-mqtt-passwords.sh
```

Enter the exact same four MQTT passwords used in `.env`. The helper writes hashed credentials to ignored `secrets/mosquitto.passwd`.

## Step 4 — Validate Compose before startup

```bash
docker compose config
```

Check:
- Broker only publishes `127.0.0.1:8883:8883`.
- MMS API publishes `127.0.0.1:5001:5000` for local HTTP practice only.
- No host ports are published for MMS subscriber, event collector, ML detector, AI investigator or SIEM adapter.
- MQTT clients use broker port 8883 and mount the local CA read-only.
- The broker certificate/key, password database and local secrets are read-only mounts.

## Step 5 — Build and start the full lab

```bash
docker compose up -d --build
docker compose ps
docker compose logs --tail=80 broker meter-001 meter-002 meter-003 mms-subscriber
```

Meter logs should show published telemetry over TLS. MMS subscriber logs should show accepted synthetic records. Services include the private collector, synthetic ML detector, read-only investigator, and mock/Splunk-capable SIEM adapter. Some stages have APIs for controlled manual testing; not every producer is automatically integrated yet.

## Step 6 — Observe telemetry with a TLS-verified subscriber

```bash
docker run --rm -it --network abc-mqtt-private-network \
  -v "$PWD/secrets/pki/ca.crt:/certs/ca.crt:ro" eclipse-mosquitto:2 \
  mosquitto_sub -h broker -p 8883 --cafile /certs/ca.crt \
  -u mms_sub -P 'YOUR_LOCAL_MMS_SUB_PASSWORD' \
  -t 'meters/+/telemetry' -v
```

Replace the password placeholder locally. The CA trust and broker hostname verification are active; do not use `--insecure`. Stop with Ctrl+C.

## Step 7 — Negative ACL test (authorized lab only)

Attempt to publish as METER-001 into METER-002's topic:

```bash
docker run --rm -it --network abc-mqtt-private-network \
  -v "$PWD/secrets/pki/ca.crt:/certs/ca.crt:ro" eclipse-mosquitto:2 \
  mosquitto_pub -h broker -p 8883 --cafile /certs/ca.crt \
  -u METER-001 -P 'YOUR_LOCAL_METER_001_PASSWORD' \
  -t 'meters/METER-002/telemetry' \
  -m '{"synthetic":true,"test":"unauthorized-topic"}'
```

Expected: broker denies the publish due to ACL. Do not use real telemetry. A permitted write is only to `meters/METER-001/telemetry`.

## Step 8 — Verify host isolation and container hardening

```bash
docker network inspect abc-mqtt-private-network
docker inspect abc-mqtt-broker --format '{{json .HostConfig.PortBindings}}'
docker inspect abc-meter-001 --format 'User={{.Config.User}} ReadonlyRootfs={{.HostConfig.ReadonlyRootfs}}'
```

Confirm the broker host binding is loopback, the private bridge contains lab services, and containers use non-root UIDs, dropped capabilities, read-only root filesystems, and no-new-privileges.

## Stop and clean up

```bash
docker compose down
```

Named volumes retain lab data. Use `docker compose down -v` only when you intentionally want to erase local persisted broker, MMS, collector and SIEM state.

## Security scope

TLS 1.3 here provides transport confidentiality and server authentication; MQTT username/password and topic ACLs provide broker-level client authorization. This is not post-quantum TLS. The hybrid cryptography demo is a separate application-level prototype. API HTTP is bound to host loopback only and must not be exposed on a LAN/public interface; an HTTPS reverse-proxy stage remains planned.
