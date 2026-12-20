"""MQTT application-layer hybrid encryption and hybrid signatures for the lab."""
import base64
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
try:
    from .hybrid_envelope import seal, open_envelope
    from .hybrid_signatures import sign_message, verify_message
except ImportError:  # pytest executes with crypto/ as its working directory
    from hybrid_envelope import seal, open_envelope
    from hybrid_signatures import sign_message, verify_message

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def protect(payload, topic, meter_keys, mms_public):
    aad = topic.encode("utf-8")
    encrypted = seal(canonical(payload), mms_public["classical_public_b64"],
                     mms_public["pq_public_b64"], aad=aad)
    signed = sign_message(canonical(encrypted), meter_keys["classical_private"],
                          meter_keys["pq_private"], context=aad)
    return {"version": 1, "meter_id": payload["meter_id"], "topic": topic,
            "sequence": payload["sequence"], "envelope": encrypted, "signatures": signed}

def verify_and_decrypt(packet, topic, signer_public, mms_private):
    if not isinstance(packet, dict) or packet.get("version") != 1:
        raise ValueError("unsupported secure telemetry packet")
    if packet.get("topic") != topic or not isinstance(packet.get("meter_id"), str):
        raise ValueError("packet topic or meter identity mismatch")
    encrypted, signatures = packet.get("envelope"), packet.get("signatures")
    if not isinstance(encrypted, dict) or not isinstance(signatures, dict):
        raise ValueError("missing encrypted envelope or signatures")
    context = topic.encode("utf-8")
    if not verify_message(canonical(encrypted), signatures,
                          signer_public["classical_public_b64"],
                          signer_public["pq_public_b64"], context=context):
        raise ValueError("hybrid signature verification failed")
    plaintext = open_envelope(encrypted, mms_private["classical_private"],
                              mms_private["pq_private"])
    payload = json.loads(plaintext.decode("utf-8"))
    if payload.get("meter_id") != packet["meter_id"] or payload.get("sequence") != packet["sequence"]:
        raise ValueError("signed packet metadata mismatch")
    return payload

def load_json(path):
    with open(path, "r", encoding="utf-8") as stream:
        return json.load(stream)

def load_meter_private(data):
    return {"classical_private": Ed25519PrivateKey.from_private_bytes(base64.b64decode(data["classical_private_b64"])),
            "pq_private": base64.b64decode(data["pq_private_b64"])}

def load_mms_private(data):
    return {"classical_private": X25519PrivateKey.from_private_bytes(base64.b64decode(data["classical_private_b64"])),
            "pq_private": base64.b64decode(data["pq_private_b64"])}
