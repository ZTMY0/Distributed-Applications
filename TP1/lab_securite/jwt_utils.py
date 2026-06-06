#!/usr/bin/env python3
"""
Utilitaires JWT minimalistes (HS256) — stdlib uniquement.
Utilisé pour démontrer Spoofing et Elevation of Privilege dans le lab.
"""

import base64
import hashlib
import hmac
import json
import time


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_jwt(payload: dict, secret: str) -> str:
    """Crée un JWT signé avec HMAC-SHA256."""
    header = {"alg": "HS256", "typ": "JWT"}
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode())
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode())
    message = f"{header_b64}.{payload_b64}".encode()
    signature = hmac.new(secret.encode(), message, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def verify_jwt(token: str, secret: str, issuer: str = "sgdd-auth") -> dict | None:
    """
    Vérifie la signature, l'expiration et l'émetteur.
    Retourne le payload si valide, None sinon.
    """
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None

        header_b64, payload_b64, sig_b64 = parts
        message = f"{header_b64}.{payload_b64}".encode()
        expected_sig = hmac.new(secret.encode(), message, hashlib.sha256).digest()
        if not hmac.compare_digest(_b64url_decode(sig_b64), expected_sig):
            return None

        payload = json.loads(_b64url_decode(payload_b64))
        if payload.get("iss") != issuer:
            return None
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except (json.JSONDecodeError, ValueError, KeyError):
        return None


def forge_jwt_with_wrong_secret(payload: dict) -> str:
    """Simule un attaquant qui signe avec un secret deviné/incorrect."""
    return create_jwt(payload, secret="secret-devine-par-attaqueur")


def forge_jwt_tampered_role(token: str, new_role: str) -> str:
    """
    Simule un attaquant qui modifie le payload sans re-signer
    (ne fonctionne pas si le serveur vérifie la signature).
    """
    header_b64, payload_b64, _ = token.split(".")
    payload = json.loads(_b64url_decode(payload_b64))
    payload["role"] = new_role
    tampered_payload_b64 = _b64url_encode(
        json.dumps(payload, separators=(",", ":")).encode()
    )
    return f"{header_b64}.{tampered_payload_b64}.signature-invalide"
