#!/usr/bin/env python3
"""
Client attaquant — démontre Spoofing et Elevation of Privilege (STRIDE).
Teste le serveur vulnérable ET le serveur sécurisé.
"""

import json
import time
import urllib.error
import urllib.request

from jwt_utils import create_jwt, forge_jwt_tampered_role, forge_jwt_with_wrong_secret

VULNERABLE_URL = "http://127.0.0.1:8770"
SECURE_URL = "http://127.0.0.1:8771"
REAL_SECRET = "cle-secrete-sgdd-en-vault-rotation-30j"


def _request(url: str, token: str | None = None) -> tuple[int, dict | None]:
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=2) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"error": body}
    except (urllib.error.URLError, TimeoutError) as e:
        return 0, {"error": str(e)}


def _print_result(scenario: str, status: int, data: dict | None):
    icon = "✅" if status == 200 else "🚫"
    print(f"\n{icon} {scenario}")
    print(f"   HTTP {status} — {data}")


def attack_vulnerable_server():
    print("\n" + "=" * 60)
    print("ATTAQUE 1 — Serveur VULNÉRABLE (sans auth)")
    print("=" * 60)

    status, data = _request(f"{VULNERABLE_URL}/documents/2")
    _print_result("Accès document confidentiel SANS token", status, data)


def attack_secure_server():
    print("\n" + "=" * 60)
    print("ATTAQUE 2 — Serveur SÉCURISÉ (contre-mesures actives)")
    print("=" * 60)

    status, data = _request(f"{SECURE_URL}/documents/2")
    _print_result("Sans token", status, data)

    forged = forge_jwt_with_wrong_secret({
        "sub": "eve",
        "role": "admin",
        "iss": "sgdd-auth",
        "exp": int(time.time()) + 3600,
    })
    status, data = _request(f"{SECURE_URL}/documents/2", forged)
    _print_result("JWT forgé (mauvais secret)", status, data)

    legit_reader = create_jwt(
        {"sub": "alice", "role": "reader", "iss": "sgdd-auth", "exp": int(time.time()) + 3600},
        REAL_SECRET,
    )
    tampered = forge_jwt_tampered_role(legit_reader, "admin")
    status, data = _request(f"{SECURE_URL}/documents/2", tampered)
    _print_result("JWT altéré (role reader→admin, signature invalide)", status, data)

    legit_admin = create_jwt(
        {"sub": "admin", "role": "admin", "iss": "sgdd-auth", "exp": int(time.time()) + 3600},
        REAL_SECRET,
    )
    status, data = _request(f"{SECURE_URL}/documents/2", legit_admin)
    _print_result("JWT légitime admin (accès autorisé)", status, data)


if __name__ == "__main__":
    print("🔓 Lab Sécurité — Simulation d'attaques STRIDE")
    attack_vulnerable_server()
    attack_secure_server()
    print("\n📋 Consultez audit.jsonl pour les traces d'audit du serveur sécurisé.")
