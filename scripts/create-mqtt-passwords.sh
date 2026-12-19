#!/usr/bin/env sh
set -eu

# Creates local ignored secrets/mosquitto.passwd. This file must never be committed.
mkdir -p secrets
chmod 700 secrets
rm -f secrets/mosquitto.passwd

printf '%s\n' 'Create credentials for each simulated meter and the MMS subscriber.'
printf '%s\n' 'Mosquitto will prompt interactively for each password.'

# Uses the official Mosquitto container to avoid installing broker utilities on host.
docker run --rm -it -v "$(pwd)/secrets:/mosquitto/config" eclipse-mosquitto:2 \
  mosquitto_passwd -c /mosquitto/config/mosquitto.passwd METER-001

docker run --rm -it -v "$(pwd)/secrets:/mosquitto/config" eclipse-mosquitto:2 \
  mosquitto_passwd /mosquitto/config/mosquitto.passwd METER-002

docker run --rm -it -v "$(pwd)/secrets:/mosquitto/config" eclipse-mosquitto:2 \
  mosquitto_passwd /mosquitto/config/mosquitto.passwd METER-003

docker run --rm -it -v "$(pwd)/secrets:/mosquitto/config" eclipse-mosquitto:2 \
  mosquitto_passwd /mosquitto/config/mosquitto.passwd mms_sub

chmod 600 secrets/mosquitto.passwd
printf '%s\n' 'Password database created at secrets/mosquitto.passwd (ignored by Git).'
printf '%s\n' 'Now set matching passwords in your local .env file.'
