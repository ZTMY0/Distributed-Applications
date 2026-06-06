"""TP 7.1 + 7.2 — Contrat Document JSON, validation et versioning v1/v2."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, asdict
from typing import List

from shared.validation_helpers import (
    check_allowlist,
    check_iso8601,
    check_positive_int,
    check_str_length,
    reject_unknown_fields,
)

logger = logging.getLogger(__name__)

ALLOWED_CLASSIFICATIONS = {"public", "internal", "confidential", "secret"}
MAX_TAGS = 20
MAX_TAG_LEN = 50
EXCLUDED_FIELDS = {"_internal_score"}

# v1 : id, title, author
V1_FIELDS = {"id", "title", "author"}
# v2 : + tags, classification, created_at
V2_FIELDS = V1_FIELDS | {"tags", "classification", "created_at"}

# Politique : refuser les champs inconnus (fail closed — voir matrice TP 7.2)
REJECT_UNKNOWN_FIELDS = True


@dataclass
class Document:
    id: int
    title: str
    author: str
    tags: List[str] = field(default_factory=list)
    classification: str = "internal"
    created_at: str | None = None
    _internal_score: float = field(default=0.0, repr=False)


def serialize_document(doc: Document) -> str:
    data = {k: v for k, v in asdict(doc).items() if k not in EXCLUDED_FIELDS and v is not None}
    return json.dumps(data, ensure_ascii=False)


def _validate_document_fields(data: dict, *, v2: bool) -> list[str]:
    errors: list[str] = []
    allowed = V2_FIELDS if v2 else V1_FIELDS
    if REJECT_UNKNOWN_FIELDS:
        reject_unknown_fields(data, allowed, errors)

    for f in ("id", "title", "author"):
        if f not in data:
            errors.append(f"Champ obligatoire manquant : {f}")

    if "id" in data:
        check_positive_int(data["id"], "id", errors)

    if "title" in data:
        check_str_length(data["title"], "title", 1, 200, errors, strip=True)
    if "author" in data:
        check_str_length(data["author"], "author", 1, 100, errors)

    if v2:
        tags = data.get("tags", [])
        if "tags" in data:
            if not isinstance(tags, list):
                errors.append("'tags' doit être une liste")
            elif len(tags) > MAX_TAGS:
                errors.append("Trop de tags")
            else:
                for i, tag in enumerate(tags):
                    if not isinstance(tag, str):
                        errors.append(f"tag[{i}] doit être une chaîne")
                    elif len(tag) < 1 or len(tag) > MAX_TAG_LEN:
                        errors.append(f"tag[{i}] longueur invalide")

        classification = data.get("classification", "internal")
        if "classification" in data:
            check_allowlist(classification, "classification", ALLOWED_CLASSIFICATIONS, errors)

        if "created_at" in data:
            check_iso8601(data["created_at"], "created_at", errors)

    return errors


def deserialize_document_v1(raw: str) -> Document:
    """Lecteur v1 — ignore tags/classification si présents (lecture tolérante)."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.warning("JSON invalide : %s", e)
        raise ValueError("Payload invalide") from e

    if not isinstance(data, dict):
        raise ValueError("Payload invalide")

    errors: list[str] = []
    for f in ("id", "title", "author"):
        if f not in data:
            errors.append(f"Champ obligatoire manquant : {f}")
    if "id" in data:
        check_positive_int(data["id"], "id", errors)
    if "title" in data:
        check_str_length(data["title"], "title", 1, 200, errors, strip=True)
    if "author" in data:
        check_str_length(data["author"], "author", 1, 100, errors)

    if errors:
        logger.warning("Validation v1 échouée : %s", errors)
        raise ValueError("Payload invalide")

    return Document(
        id=data["id"],
        title=data["title"].strip(),
        author=data["author"].strip(),
    )


def deserialize_document_v2(raw: str) -> Document:
    """Lecteur v2 — accepte payloads v1 (champs manquants → défauts)."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.warning("JSON invalide : %s", e)
        raise ValueError("Payload invalide") from e

    if not isinstance(data, dict):
        raise ValueError("Payload invalide")

    errors: list[str] = []
    if REJECT_UNKNOWN_FIELDS:
        reject_unknown_fields(data, V2_FIELDS, errors)

    for f in ("id", "title", "author"):
        if f not in data:
            errors.append(f"Champ obligatoire manquant : {f}")

    if "id" in data:
        check_positive_int(data["id"], "id", errors)
    if "title" in data:
        check_str_length(data["title"], "title", 1, 200, errors, strip=True)
    if "author" in data:
        check_str_length(data["author"], "author", 1, 100, errors)

    tags = data.get("tags", [])
    if "tags" in data:
        if not isinstance(tags, list):
            errors.append("'tags' doit être une liste")
        elif len(tags) > MAX_TAGS:
            errors.append("Trop de tags")
        else:
            for i, tag in enumerate(tags):
                if not isinstance(tag, str):
                    errors.append(f"tag[{i}] doit être une chaîne")
                elif len(tag) < 1 or len(tag) > MAX_TAG_LEN:
                    errors.append(f"tag[{i}] longueur invalide")

    classification = data.get("classification", "internal")
    if "classification" in data:
        check_allowlist(classification, "classification", ALLOWED_CLASSIFICATIONS, errors)

    if "created_at" in data:
        check_iso8601(data["created_at"], "created_at", errors)

    if errors:
        logger.warning("Validation v2 échouée : %s", errors)
        raise ValueError("Payload invalide")

    created_at = data.get("created_at")

    return Document(
        id=data["id"],
        title=data["title"].strip(),
        author=data["author"].strip(),
        tags=tags if isinstance(tags, list) else [],
        classification=classification,
        created_at=created_at,
    )


deserialize_document = deserialize_document_v2
