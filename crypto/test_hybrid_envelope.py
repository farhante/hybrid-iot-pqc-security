"""Unit tests for the hybrid envelope lab prototype."""
import pytest
from cryptography.exceptions import InvalidTag

from crypto.hybrid_envelope import generate_recipient_keys, open_envelope, seal


def test_round_trip_and_aad():
    keys = generate_recipient_keys()
    aad = b"meters/METER-001/telemetry"
    message = b'{"meter_id":"METER-001","synthetic":true}'
    envelope = seal(message, keys["classical_public_b64"], keys["pq_public_b64"], aad)
    assert open_envelope(envelope, keys["classical_private"], keys["pq_private"]) == message


def test_tampered_ciphertext_is_rejected():
    keys = generate_recipient_keys()
    envelope = seal(b"test payload", keys["classical_public_b64"], keys["pq_public_b64"])
    envelope["ciphertext_b64"] = envelope["ciphertext_b64"][:-4] + "AAAA"
    with pytest.raises(Exception):
        open_envelope(envelope, keys["classical_private"], keys["pq_private"])


def test_wrong_aad_fails_authentication():
    keys = generate_recipient_keys()
    envelope = seal(b"telemetry", keys["classical_public_b64"], keys["pq_public_b64"], b"topic-a")
    envelope["aad_b64"] = "dG9waWMtYg=="  # topic-b
    with pytest.raises(InvalidTag):
        open_envelope(envelope, keys["classical_private"], keys["pq_private"])
