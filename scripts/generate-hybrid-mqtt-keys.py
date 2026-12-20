#!/usr/bin/env python3
"""Generate lab-only hybrid application keys; output is ignored by Git."""
import base64
import json
import os
import sys
from pathlib import Path
from cryptography.hazmat.primitives import serialization

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from crypto.hybrid_envelope import generate_recipient_keys
from crypto.hybrid_signatures import generate_signing_keys

if os.geteuid() != 0:
    raise SystemExit("Run this lab key provisioner as root (for example, sudo .venv/bin/python scripts/generate-hybrid-mqtt-keys.py) so private key files can be assigned to the non-root container UIDs.")

OUT = ROOT / "secrets" / "pqc"
OUT.mkdir(parents=True, exist_ok=True)

def b64(data): return base64.b64encode(data).decode("ascii")
def write(name, value, mode=0o600, owner=None):
    path = OUT / name
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    os.chmod(path, mode)
    # Container processes use the fixed non-root UIDs declared by the images.
    # Root provisioning can assign host bind-mounted key files to those UIDs.
    if owner and os.geteuid() == 0:
        os.chown(path, owner[0], owner[1])
def raw_private(key):
    return key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                             serialization.NoEncryption())

recipient = generate_recipient_keys()
mms_public = {"classical_public_b64": recipient["classical_public_b64"],
              "pq_public_b64": recipient["pq_public_b64"]}
mms_private = {"classical_private_b64": b64(raw_private(recipient["classical_private"])),
               "pq_private_b64": b64(recipient["pq_private"])}
write("mms-public.json", mms_public, mode=0o644)
write("mms-private.json", mms_private, owner=(10002, 10002))
signer_registry = {}
for meter_id in ("METER-001", "METER-002", "METER-003"):
    keys = generate_signing_keys()
    private = {"classical_private_b64": b64(raw_private(keys["classical_private"])),
               "pq_private_b64": b64(keys["pq_private"]),
               "classical_public_b64": keys["classical_public_b64"],
               "pq_public_b64": keys["pq_public_b64"]}
    write(f"{meter_id.lower()}-signing.json", private, owner=(10001, 10001))
    signer_registry[meter_id] = {
        "classical_public_b64": keys["classical_public_b64"],
        "pq_public_b64": keys["pq_public_b64"]}
write("mms-signers.json", signer_registry, mode=0o644, owner=(10002, 10002))
print(f"Generated lab keys under {OUT}. Private keys are chmod 0600 and, when run as root, owned by container UIDs 10001 (meters) and 10002 (MMS). Never commit these files.")
