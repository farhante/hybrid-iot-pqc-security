"""MQTT application-layer hybrid encryption and hybrid signatures for the lab."""
import json
from crypto.hybrid_envelope import seal, open_envelope
from crypto.hybrid_signatures import sign_message, verify_message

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
    encrypted = packet.get("envelope")
    signatures = packet.get("signatures")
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
