# MMS REST API Lab

This API is a read-only interface to simulated meter telemetry. Authentication uses a locally configured PBKDF2 password hash and short-lived HS256 JWT bearer token.

## Configure credentials (Kali Linux)

From the repository root, copy the sample environment:

```bash
cp .env.example .env
```

Generate a random JWT signing secret. Copy the generated output into `API_JWT_SECRET` in your local `.env`:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Generate an administrator password hash without echoing the plaintext password. Copy the output into `ADMIN_PASSWORD_HASH`:

```bash
python3 -m venv .venv-api
source .venv-api/bin/activate
pip install -r api/requirements.txt
python3 -c "from getpass import getpass; from werkzeug.security import generate_password_hash; print(generate_password_hash(getpass('Admin password: ')))"
```

Also replace the four MQTT password placeholders in `.env`. Do not share or commit `.env`.

## Build and run

After the MQTT password database has been generated according to [the MQTT lab guide](../docs/stage-2-mqtt-lab.md):

```bash
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs --tail=50 mms-api mms-subscriber
```

The API port is published to host loopback only: `127.0.0.1:5001`. This current lab endpoint is HTTP for local practice; it is not to be exposed to a LAN or public network. TLS reverse proxy and certificate validation are planned.

## Obtain a token and query telemetry

```bash
curl -s http://127.0.0.1:5001/auth/token \
  -H 'Content-Type: application/json' \
  -d '{"username":"lab_admin","password":"YOUR_LOCAL_ADMIN_PASSWORD"}'
```

Put the returned access token in a shell variable (avoid sharing it or saving it in shell history):

```bash
read -rsp 'JWT: ' TOKEN; echo
curl -s http://127.0.0.1:5001/api/v1/telemetry \
  -H "Authorization: Bearer $TOKEN"
unset TOKEN
```

Optional meter filter:

```bash
curl -s 'http://127.0.0.1:5001/api/v1/telemetry?meter_id=METER-001&limit=20' \
  -H "Authorization: Bearer $TOKEN"
```

## Security controls represented

- Password verification against a stored hash, not plaintext.
- JWT signature verification with explicit HS256 allowlist, issuer, audience and expiry claims.
- Short token lifetime (10 minutes by default).
- Bearer token required for telemetry endpoint.
- Meter ID allowlist, bounded result limit and parameterized SQL.
- API container runs as non-root; shared SQLite volume mounted read-only.
- Loopback-only host port binding, request body size limit and security response headers.

This is a training implementation. It lacks production identity federation, MFA, rate limiting, TLS termination, secret manager integration, and full audit/monitoring; those are future controls and must not be represented as completed.
