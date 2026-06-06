"""Helpers de validation communs (fail closed)."""

import re
from datetime import datetime

ISO8601_Z = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,30}$")


def check_positive_int(value, field: str, errors: list[str]) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        errors.append(f"'{field}' doit être un entier")
    elif value <= 0:
        errors.append(f"'{field}' doit être > 0")


def check_str_length(
    value,
    field: str,
    min_len: int,
    max_len: int,
    errors: list[str],
    *,
    strip: bool = False,
) -> str | None:
    if not isinstance(value, str):
        errors.append(f"'{field}' doit être une chaîne")
        return None
    text = value.strip() if strip else value
    if len(text) < min_len or len(text) > max_len:
        errors.append(f"'{field}' longueur invalide ({min_len}–{max_len})")
    return text


def check_allowlist(value, field: str, allowed: set[str], errors: list[str]) -> None:
    if value not in allowed:
        errors.append(f"'{field}' valeur non autorisée")


def check_iso8601(value, field: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not ISO8601_Z.match(value):
        errors.append(f"'{field}' format ISO 8601 invalide")
        return
    try:
        datetime.strptime(value.removesuffix("Z"), "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        errors.append(f"'{field}' date invalide")


def reject_unknown_fields(data: dict, allowed: set[str], errors: list[str]) -> None:
    extra = set(data.keys()) - allowed
    if extra:
        errors.append(f"Champs inconnus refusés : {sorted(extra)}")
