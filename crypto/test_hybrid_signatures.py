"""Tests for the Ed25519 + ML-DSA-65 hybrid signature prototype."""
from crypto.hybrid_signatures import generate_signing_keys, sign_message, verify_message


def test_hybrid_signature_round_trip_and_topic_context():
    keys = generate_signing_keys()
    message = b'{"meter_id":"METER-001","sequence":7,"synthetic":true}'
    context = b"meters/METER-001/telemetry"
    signatures = sign_message(
        message, keys["classical_private"], keys["pq_private"], context
    )
    assert verify_message(
        message, signatures, keys["classical_public_b64"],
        keys["pq_public_b64"], context,
    )


def test_modified_message_is_rejected():
    keys = generate_signing_keys()
    message = b"meter reading: 10"
    signatures = sign_message(message, keys["classical_private"], keys["pq_private"])
    assert not verify_message(
        b"meter reading: 11", signatures, keys["classical_public_b64"],
        keys["pq_public_b64"],
    )


def test_wrong_topic_context_is_rejected():
    keys = generate_signing_keys()
    message = b"telemetry"
    signatures = sign_message(
        message, keys["classical_private"], keys["pq_private"], b"topic-a"
    )
    assert not verify_message(
        message, signatures, keys["classical_public_b64"],
        keys["pq_public_b64"], b"topic-b",
    )


def test_tampered_signature_is_rejected():
    keys = generate_signing_keys()
    message = b"telemetry"
    signatures = sign_message(message, keys["classical_private"], keys["pq_private"])
    signatures["ml_dsa_65_signature_b64"] = signatures["ml_dsa_65_signature_b64"][:-4] + "AAAA"
    assert not verify_message(
        message, signatures, keys["classical_public_b64"], keys["pq_public_b64"]
    )


def test_signature_from_wrong_public_key_is_rejected():
    signer = generate_signing_keys()
    other = generate_signing_keys()
    message = b"telemetry"
    signatures = sign_message(message, signer["classical_private"], signer["pq_private"])
    assert not verify_message(
        message, signatures, other["classical_public_b64"], other["pq_public_b64"]
    )
