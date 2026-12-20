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

OUT = ROOT / "secrets" / "pqc"
OUT.mkdir(parents=True, exist_ok=True)
def b64(data): return base64.b64encode(data).decode("ascii")
def write(name, value):
    path = OUT / name
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    os.chmod(path, 0o600)
def raw_private(key):
    return key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                             serialization.NoEncryption())

recipient = generate_recipient_keys()
mms_public = {"classical_public_b64": recipient["classical_public_b64"],
              "pq_public_b64": recipient["pq_public_b64"]}
mms_private = {"classical_private_b64": b64(raw_private(recipient["classical_private"])),
               "pq_private_b64": b64(recipient["pq_private"])}
write("mms-public.json", mms_public)
write("mms-private.json", mms_private)
signer_registry = {}
for meter_id in ("METER-001", "METER-002", "METER-003"):
    keys = generate_signing_keys()
    private = {"classical_private_b64": b64(raw_private(keys["classical_private"])),
               "pq_private_b64": b64(keys["pq_private"]),
               "classical_public_b64": keys["classical_public_b64"],
               "pq_public_b64": keys["pq_public_b64"]}
    write(f"{meter_id.lower()}-signing.json", private)
    signer_registry[meter_id] = {
        "classical_public_b64": keys["classical_public_b64"],
        "pq_public_b64": keys["pq_public_b64"]}
write("mms-signers.json", signer_registry)
print(f"Generated lab keys under {OUT}. Protect these files; do not commit or share private keys.")
