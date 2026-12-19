# Stage 2 — MQTT Broker and Simulated Smart Meters

## Stage objectives

- Deploy Mosquitto and three simulated meter publisher containers.
- Understand MQTT broker/client/topic roles.
- Configure broker authentication and per-meter topic ACLs.
- Restrict the published host port to loopback and keep meter containers on a private Docker bridge.
- Observe synthetic telemetry, then verify an unauthorized topic publish is denied.
- Add TLS listener/certificates in the next substage; the initial setup is intentionally a loopback-only authentication/ACL exercise.

## Prerequisites

Docker Engine and Docker Compose plugin installed and running on the Kali Linux lab VM. Run commands from the repository root.

## Step 1 — Prepare local credentials

```bash
cp .env.example .env
nano .env
```

Set four distinct, strong passwords (one each for METER-001, METER-002, METER-003 and MMS_SUB). Keep `.env` local. It is excluded by `.gitignore`.

Create the broker's hashed password file:

```bash
chmod +x scripts/create-mqtt-passwords.sh
./scripts/create-mqtt-passwords.sh
```

The helper asks you to enter each password interactively. Enter the same meter passwords that you configured in `.env`. `mosquitto_passwd` stores password hashes in `secrets/mosquitto.passwd`; do not commit this file.

## Step 2 — Validate Compose configuration

```bash
docker compose config
```

Review that only `127.0.0.1:1883` is published and the broker's password file is mounted read-only. If Compose reports an unset password variable, verify `.env` exists and has values.

## Step 3 — Build and start the lab

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f broker
```

Expected services: broker and three meter simulators. Meter logs should show messages being published to each meter's own topic. Stop following logs with Ctrl+C (containers remain running).

## Step 4 — Inspect topic ACLs and telemetry

From the repository root, run a temporary authenticated subscriber using the official Mosquitto image. Replace `YOUR_MMS_SUB_PASSWORD` with the local password for `mms_sub` (do not paste it into GitHub or a public terminal recording):

```bash
docker run --rm -it --network abc-mqtt-private-network eclipse-mosquitto:2 \
  mosquitto_sub -h broker -p 1883 -u mms_sub -P 'YOUR_MMS_SUB_PASSWORD' \
  -t 'meters/+/telemetry' -v
```

This subscriber is read-only per the ACL. Use Ctrl+C to stop.

## Step 5 — Negative ACL test (authorized lab only)

A meter identity must not publish to a different meter's topic. Run a temporary client using the METER-001 password, then attempt to publish to the METER-002 topic. Replace the placeholder with the local password:

```bash
docker run --rm -it --network abc-mqtt-private-network eclipse-mosquitto:2 \
  mosquitto_pub -h broker -p 1883 -u METER-001 -P 'YOUR_METER_001_PASSWORD' \
  -t 'meters/METER-002/telemetry' -m '{"synthetic":true,"test":"unauthorized-topic"}'
```

Expected result: broker denies the publish and logs an ACL error. The test client should not be able to publish into another meter's topic. Also test allowed publish to `meters/METER-001/telemetry` only with synthetic data.

## Step 6 — Inspect isolation and hardening

```bash
docker network inspect abc-mqtt-private-network
docker inspect abc-mqtt-broker --format '{{json .HostConfig.PortBindings}}'
docker inspect abc-meter-001 --format 'User={{.Config.User}} ReadonlyRootfs={{.HostConfig.ReadonlyRootfs}}'
```

Confirm the meter and broker services are attached to the private bridge. The broker host port binding should be `127.0.0.1:1883`, not `0.0.0.0:1883`. Meter images run as a non-root UID; containers drop Linux capabilities and use read-only root filesystems.

## Step 7 — Stop and clean up

```bash
docker compose down
```

This removes the lab containers and network but preserves the named broker data volume. To also remove the lab broker volume, use `docker compose down -v` only if you intentionally want to erase persisted broker state.

## Important security note

This first substage is a local authentication and ACL exercise, not a complete secure deployment. The broker listener is mapped to host loopback and should remain isolated. The next task adds TLS (MQTT over TLS on port 8883), CA and broker certificates, and client-side certificate validation. Never use this unencrypted 1883 configuration on a shared or production network.
