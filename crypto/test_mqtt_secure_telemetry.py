"""End-to-end unit tests for the MQTT hybrid application-crypto layer."""
import pytest
from crypto.hybrid_envelope import generate_recipient_keys
from crypto.hybrid_signatures import generate_signing_keys
from crypto.mqtt_secure_telemetry import protect, verify_and_decrypt

def test_secure_packet_round_trip_and_signature_gate():
    meter = generate_signing_keys()
    recipient = generate_recipient_keys()
    meter_private = {"classical_private": meter["classical_private"], "pq_private": meter["pq_private"]}
    mms_public = {"classical_public_b64": recipient["classical_public_b64"],
                  "pq_public_b64": recipient["pq_public_b64"]}
    mms_private = {"classical_private": recipient["classical_private"], "pq_private": recipient["pq_private"]}
    signer_public = {"classical_public_b64": meter["classical_public_b64"],
                     "pq_public_b64": meter["pq_public_b64"]}
    payload = {"meter_id":"METER-001","message_id":"test-uuid","sequence":7,
               "timestamp":"2026-12-20T00:00:00+00:00","active_power_kw":1.2,
               "voltage_v":230.0,"current_a":5.0,"synthetic":True}
    topic = "meters/METER-001/telemetry"
    packet = protect(payload, topic, meter_private, mms_public)
    assert verify_and_decrypt(packet, topic, signer_public, mms_private) == payload

def test_modified_ciphertext_fails_signature_verification():
    meter = generate_signing_keys()
    recipient = generate_recipient_keys()
    packet = protect({"meter_id":"METER-001","sequence":1}, "meters/METER-001/telemetry",
                     {"classical_private":meter["classical_private"],"pq_private":meter["pq_private"]},
                     {"classical_public_b64":recipient["classical_public_b64"],
                      "pq_public_b64":recipient["pq_public_b64"]})
    packet["envelope"]["ciphertext_b64"] += "A"
    with pytest.raises(ValueError, match="signature verification failed"):
        verify_and_decrypt(packet, "meters/METER-001/telemetry",
            {"classical_public_b64":meter["classical_public_b64"],"pq_public_b64":meter["pq_public_b64"]},
            {"classical_private":recipient["classical_private"],"pq_private":recipient["pq_private"]})
