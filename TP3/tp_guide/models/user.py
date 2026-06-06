"""TP 7.1 — Contrat UserPublic JSON + validation stricte."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, asdict

from shared.validation_helpers import (
    USERNAME_RE,
    check_allowlist,
    check_str_length,
    reject_unknown_fields,
)

logger = logging.getLogger(__name__)

ALLOWED_ROLES = {"viewer", "editor", "admin"}
USER_FIELDS = {"username", "display_name", "role"}
EXCLUDED_FIELDS: set[str] = set()


@dataclass
class UserPublic:
    username: str
    display_name: str
    role: str


def serialize_user(user: UserPublic) -> str:
    data = {k: v for k, v in asdict(user).items() if k not in EXCLUDED_FIELDS}
    return json.dumps(data, ensure_ascii=False)


def deserialize_user(raw: str) -> UserPublic:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.warning("JSON invalide : %s", e)
        raise ValueError("Payload invalide") from e

    if not isinstance(data, dict):
        raise ValueError("Payload invalide")

    errors: list[str] = []
    reject_unknown_fields(data, USER_FIELDS, errors)

    for f in USER_FIELDS:
        if f not in data:
            errors.append(f"Champ obligatoire manquant : {f}")

    username = data.get("username")
    if username is not None:
        if not isinstance(username, str) or not USERNAME_RE.match(username):
            errors.append("'username' invalide (3–30 alphanum + _)")

    check_str_length(data.get("display_name"), "display_name", 1, 100, errors)
    if "role" in data:
        check_allowlist(data["role"], "role", ALLOWED_ROLES, errors)

    if errors:
        logger.warning("Validation UserPublic échouée : %s", errors)
        raise ValueError("Payload invalide")

    return UserPublic(
        username=data["username"],
        display_name=data["display_name"].strip(),
        role=data["role"],
    )
