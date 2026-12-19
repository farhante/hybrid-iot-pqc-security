#!/usr/bin/env sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT_DIR"

VENV_DIR=".venv-project-tests"
if [ ! -d "$VENV_DIR" ]; then
  python3 -m venv "$VENV_DIR"
fi
. "$VENV_DIR/bin/activate"

python -m pip install --upgrade pip
for requirements in \
  crypto/requirements.txt \
  mms/requirements.txt \
  api/requirements.txt \
  security-telemetry/requirements.txt \
  ai-agent/requirements.txt \
  siem/requirements.txt
do
  pip install -r "$requirements"
done

python -m pytest -v crypto mms api security-telemetry ai-agent siem
