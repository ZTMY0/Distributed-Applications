"""Sécurité : rate limiting, audit logs (TP 6.3)."""

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

AUDIT_FILE = Path(__file__).resolve().parent.parent / ".audit.log"


@dataclass
class RateLimiter:
    """Fenêtre glissante simple par clé (IP ou user_id)."""

    max_requests: int
    window_seconds: float
    _hits: dict[str, list[float]] = field(default_factory=dict)

    def allow(self, key: str) -> bool:
        now = time.time()
        hits = [t for t in self._hits.get(key, []) if now - t < self.window_seconds]
        if len(hits) >= self.max_requests:
            self._hits[key] = hits
            return False
        hits.append(now)
        self._hits[key] = hits
        return True

    def retry_after(self, key: str) -> int:
        hits = self._hits.get(key, [])
        if not hits:
            return 1
        oldest = min(hits)
        return max(1, int(self.window_seconds - (time.time() - oldest)) + 1)


class AuditLog:
    """Journal d'audit append-only en mémoire."""

    def __init__(self) -> None:
        self._entries: list[dict] = []

    def log(self, event: str, **details) -> None:
        entry = {"event": event, "ts": time.time(), **details}
        self._entries.append(entry)
        safe = dict(details)
        token = safe.get("token", "")
        if token and len(token) > 8:
            safe["token"] = f"{token[:4]}***"
        print(f"[AUDIT] {event} {safe}")
        try:
            with AUDIT_FILE.open("a") as f:
                f.write(json.dumps({"event": event, **safe}) + "\n")
        except OSError:
            pass

    def entries(self) -> list[dict]:
        return list(self._entries)


# Limites par endpoint (TP 6.3)
LOGIN_LIMITER = RateLimiter(max_requests=5, window_seconds=60)
SEARCH_LIMITER = RateLimiter(max_requests=30, window_seconds=60)
DOCUMENTS_WRITE_LIMITER = RateLimiter(max_requests=20, window_seconds=60)
GLOBAL_LIMITER = RateLimiter(max_requests=200, window_seconds=60)

AUDIT = AuditLog()
