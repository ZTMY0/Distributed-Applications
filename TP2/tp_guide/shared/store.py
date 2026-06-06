"""Stockage en mémoire partagé entre les micro-services (simulation base de données)."""

import secrets
import uuid
from datetime import datetime, timedelta, timezone

TOKEN_TTL = timedelta(hours=1)
MAX_CONTENT_BYTES = 1_000_000

USERS = {
    "editor": {
        "user_id": "usr-editor-001",
        "password": "editorpass",
        "roles": ["editor"],
    },
    "admin": {
        "user_id": "usr-admin-001",
        "password": "adminpass1",
        "roles": ["admin", "editor"],
    },
    "reader": {
        "user_id": "usr-reader-001",
        "password": "readerpass",
        "roles": ["reader"],
    },
}

documents: dict[str, dict] = {}
tokens: dict[str, dict] = {}
token_blacklist: set[str] = set()
idempotency_cache: dict[str, dict] = {}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.isoformat()


def create_token(user_id: str, roles: list[str]) -> dict:
    token = secrets.token_urlsafe(32)
    expires_at = utcnow() + TOKEN_TTL
    tokens[token] = {
        "user_id": user_id,
        "roles": roles,
        "expires_at": expires_at,
    }
    return {
        "token": token,
        "expires_at": iso(expires_at),
        "user_id": user_id,
    }


def verify_token(token: str) -> dict | None:
    if not token or token in token_blacklist:
        return None
    session = tokens.get(token)
    if not session:
        return None
    if session["expires_at"] < utcnow():
        tokens.pop(token, None)
        return None
    return session


def revoke_token(token: str) -> None:
    token_blacklist.add(token)
    tokens.pop(token, None)


def new_document_id() -> str:
    return str(uuid.uuid4())


def can_read(user_id: str, roles: list[str], doc: dict) -> bool:
    if "admin" in roles or doc["owner_id"] == user_id:
        return True
    return "reader" in roles or "editor" in roles


def can_write(user_id: str, roles: list[str], doc: dict | None = None) -> bool:
    if "admin" in roles:
        return True
    if doc is None:
        return "editor" in roles
    return doc["owner_id"] == user_id or "editor" in roles


def can_delete(user_id: str, roles: list[str], doc: dict) -> bool:
    if "admin" in roles:
        return True
    return doc["owner_id"] == user_id
