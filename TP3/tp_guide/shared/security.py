"""Contrôles sécurité : limites payload, audit, politique pickle (TP 7.4)."""

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

MAX_JSON_PAYLOAD = 1_000_000  # 1 Mo
MAX_WIRE_PAYLOAD = 512_000

AUDIT_FILE = Path(__file__).resolve().parent.parent / ".audit.log"

# Formats interdits sur entrée réseau (TP 7.4)
FORBIDDEN_NETWORK_FORMATS = {"pickle", "marshal", "yaml_unsafe", "eval"}


@dataclass
class AuditLog:
    _entries: list[dict] = field(default_factory=list)

    def log(self, event: str, **details) -> None:
        entry = {"event": event, "ts": time.time(), **details}
        self._entries.append(entry)
        safe = {k: v for k, v in details.items() if k not in ("payload", "token")}
        print(f"[AUDIT] {event} {safe}")
        try:
            with AUDIT_FILE.open("a") as f:
                f.write(json.dumps({"event": event, **safe}) + "\n")
        except OSError:
            pass

    def entries(self) -> list[dict]:
        return list(self._entries)


AUDIT = AuditLog()


def check_payload_size(raw: bytes, limit: int = MAX_JSON_PAYLOAD) -> None:
    if len(raw) > limit:
        AUDIT.log("payload_too_large", size=len(raw), limit=limit)
        raise ValueError("Payload trop volumineux")


def reject_unsafe_format(fmt: str) -> None:
    if fmt.lower() in FORBIDDEN_NETWORK_FORMATS:
        AUDIT.log("forbidden_format", format=fmt)
        raise ValueError("Format de sérialisation interdit")
