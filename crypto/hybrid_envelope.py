"""Educational PQ/T hybrid KEM + AEAD envelope prototype.
Combines ephemeral X25519 and ML-KEM-768. Lab/research profile only: this
combiner is not standardized, formally reviewed, or production key management.
"""
from __future__ import annotations
import base64, json, os, hmac
from typing import Any
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from pqcrypto.kem import ml_kem_768

PROFILE = "X25519+ML-KEM-768/HKDF-SHA256/AES-256-GCM"
_KDF_LABEL = b"ABC-Smart-Energy-PQT-hybrid-envelope-v2"

def _b64(data: bytes) -> str: return base64.b64encode(data).decode("ascii")
def _unb64(value: str) -> bytes: return base64.b64decode(value, validate=True)
def _frame(value: bytes) -> bytes:
    if len(value) > 0xffffffff: raise ValueError("input too large")
    return len(value).to_bytes(4, "big") + value

def generate_recipient_keys() -> dict[str, Any]:
    classical_private = x25519.X25519PrivateKey.generate()
    classical_public = classical_private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    pq_public, pq_private = ml_kem_768.generate_keypair()
    return {"classical_private": classical_private, "classical_public_b64": _b64(classical_public),
            "pq_private": pq_private, "pq_public_b64": _b64(pq_public)}

def _derive_key(classical_secret: bytes, pq_secret: bytes, salt: bytes, aad: bytes) -> bytes:
    # Length-prefix component inputs to avoid ambiguous concatenation; bind protocol/context in HKDF info.
    ikm = _frame(classical_secret) + _frame(pq_secret)
    info = _KDF_LABEL + _frame(aad)
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=info).derive(ikm)

def seal(plaintext: bytes, recipient_classical_public_b64: str, recipient_pq_public_b64: str, aad: bytes = b"") -> dict[str, str]:
    recipient_classical_public = x25519.X25519PublicKey.from_public_bytes(_unb64(recipient_classical_public_b64))
    ephemeral_private = x25519.X25519PrivateKey.generate()
    ephemeral_public = ephemeral_private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    classical_secret = ephemeral_private.exchange(recipient_classical_public)
    pq_ciphertext, pq_secret = ml_kem_768.encrypt(_unb64(recipient_pq_public_b64))
    salt, nonce = os.urandom(32), os.urandom(12)
    key = _derive_key(classical_secret, pq_secret, salt, aad)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, aad)
    return {"profile": PROFILE, "ephemeral_x25519_public_b64": _b64(ephemeral_public),
            "ml_kem_768_ciphertext_b64": _b64(pq_ciphertext), "hkdf_salt_b64": _b64(salt),
            "nonce_b64": _b64(nonce), "ciphertext_b64": _b64(ciphertext), "aad_b64": _b64(aad)}

def open_envelope(envelope: dict[str, str], recipient_classical_private: x25519.X25519PrivateKey,
                  recipient_pq_private: bytes, expected_aad: bytes = b"") -> bytes:
    """Decrypt only if envelope AAD equals caller's trusted expected context."""
    if envelope.get("profile") != PROFILE: raise ValueError("Unsupported cryptographic profile")
    supplied_aad = _unb64(envelope["aad_b64"])
    if not hmac.compare_digest(supplied_aad, expected_aad):
        raise ValueError("Envelope AAD does not match expected context")
    ephemeral_public = x25519.X25519PublicKey.from_public_bytes(_unb64(envelope["ephemeral_x25519_public_b64"]))
    classical_secret = recipient_classical_private.exchange(ephemeral_public)
    pq_secret = ml_kem_768.decrypt(recipient_pq_private, _unb64(envelope["ml_kem_768_ciphertext_b64"]))
    salt = _unb64(envelope["hkdf_salt_b64"])
    key = _derive_key(classical_secret, pq_secret, salt, expected_aad)
    return AESGCM(key).decrypt(_unb64(envelope["nonce_b64"]), _unb64(envelope["ciphertext_b64"]), expected_aad)

def envelope_to_json(envelope: dict[str, str]) -> str:
    return json.dumps(envelope, sort_keys=True, separators=(",", ":"))
