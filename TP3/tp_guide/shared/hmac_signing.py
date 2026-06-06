"""Signature HMAC pour intégrité des payloads inter-services (Lab Sécurité)."""

import hashlib
import hmac
import os

SECRET_KEY = os.environ.get("SERIALIZATION_HMAC_KEY", "cle_partagee_entre_services").encode()


def sign_bytes(payload: bytes) -> str:
    return hmac.new(SECRET_KEY, payload, hashlib.sha256).hexdigest()


def verify_bytes(payload: bytes, received_sig: str) -> bool:
    expected = hmac.new(SECRET_KEY, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, received_sig)
