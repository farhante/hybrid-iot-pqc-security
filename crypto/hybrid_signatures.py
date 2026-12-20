"""Hybrid classical + post-quantum message-signature prototype.

Ed25519 and ML-DSA-65 both sign the same domain-separated message. Verification
requires both signatures to pass (AND policy). This is an educational module:
public-key identity provisioning, certificates, revocation and secure key storage
must be supplied by the surrounding system.
"""
from __future__ import annotations

import base64
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from pqcrypto.sign import ml_dsa_65

PROFILE = "Ed25519+ML-DSA-65"
_DOMAIN = b"ABC-Smart-Energy-MQTT-signature-v1"


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.b64decode(value, validate=True)


def _message_to_sign(message: bytes, context: bytes) -> bytes:
    """Bind signatures to this protocol and context (e.g. MQTT topic)."""
    if len(context) > 65535:
        raise ValueError("context is too long")
    return _DOMAIN + len(context).to_bytes(2, "big") + context + message


def generate_signing_keys() -> dict[str, Any]:
    """Generate signing key pairs; keep both private keys outside Git and logs."""
    classical_private = Ed25519PrivateKey.generate()
    classical_public = classical_private.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    pq_public, pq_private = ml_dsa_65.generate_keypair()
    return {
        "classical_private": classical_private,
        "classical_public_b64": _b64(classical_public),
        "pq_private": pq_private,
        "pq_public_b64": _b64(pq_public),
    }


def sign_message(
    message: bytes,
    classical_private: Ed25519PrivateKey,
    pq_private: bytes,
    context: bytes = b"",
) -> dict[str, str]:
    """Produce both signatures over the same context-bound byte string."""
    framed = _message_to_sign(message, context)
    return {
        "profile": PROFILE,
        "ed25519_signature_b64": _b64(classical_private.sign(framed)),
        "ml_dsa_65_signature_b64": _b64(ml_dsa_65.sign(pq_private, framed)),
    }


def verify_message(
    message: bytes,
    signatures: dict[str, str],
    classical_public_b64: str,
    pq_public_b64: str,
    context: bytes = b"",
) -> bool:
    """Return True only when both Ed25519 and ML-DSA-65 signatures validate."""
    if signatures.get("profile") != PROFILE:
        return False
    framed = _message_to_sign(message, context)
    try:
        classical_public = Ed25519PublicKey.from_public_bytes(
            _unb64(classical_public_b64)
        )
        classical_public.verify(
            _unb64(signatures["ed25519_signature_b64"]), framed
        )
        pq_valid = ml_dsa_65.verify(
            _unb64(pq_public_b64), framed,
            _unb64(signatures["ml_dsa_65_signature_b64"]),
        )
        return pq_valid is True
    except (KeyError, ValueError, TypeError):
        return False
    except Exception:
        # PQ signature implementations may raise their own invalid-signature
        # exception types. Invalid input must fail closed.
        return False
