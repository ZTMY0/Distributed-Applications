#!/usr/bin/env python3
"""
Masquage des secrets dans les logs — démo Information Disclosure (STRIDE).
"""

import re


SENSITIVE_PATTERNS = [
    (re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"), "[JWT_MASQUÉ]"),
    (re.compile(r"(password|secret|token|api_key)\s*[=:]\s*\S+", re.I), r"\1=[MASQUÉ]"),
    (re.compile(r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"), "[CARTE_MASQUÉE]"),
]


def sanitize_log(message: str) -> str:
    """Masque les données sensibles avant écriture dans les logs."""
    result = message
    for pattern, replacement in SENSITIVE_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def safe_log(level: str, message: str) -> None:
    print(f"[{level}] {sanitize_log(message)}")


if __name__ == "__main__":
    print("🔒 Démo masquage des logs\n")

    dangerous_messages = [
        "Erreur auth : token=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbGljZSJ9.sig",
        "Connexion échouée password=SuperSecret123!",
        "Paiement refusé carte 4532-1234-5678-9012",
        "Utilisateur alice a consulté le document 42",
    ]

    for msg in dangerous_messages:
        print(f"  Brut    : {msg}")
        print(f"  Sanitisé: {sanitize_log(msg)}\n")
