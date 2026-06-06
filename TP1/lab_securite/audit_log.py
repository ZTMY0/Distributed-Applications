#!/usr/bin/env python3
"""
Journal d'audit structuré — démo Repudiation mitigation (STRIDE : Repudiation).
"""

import json
import time
from pathlib import Path


AUDIT_FILE = Path(__file__).parent / "audit.jsonl"


def log_access(
    user_id: str,
    action: str,
    doc_id: str,
    ip: str,
    success: bool,
    details: str = "",
) -> dict:
    """Enregistre un accès document dans un fichier JSON Lines (append-only)."""
    entry = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "user_id": user_id,
        "action": action,
        "doc_id": doc_id,
        "ip": ip,
        "success": success,
        "details": details,
    }
    with AUDIT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def read_audit_log(limit: int = 20) -> list[dict]:
    if not AUDIT_FILE.exists():
        return []
    lines = AUDIT_FILE.read_text(encoding="utf-8").strip().splitlines()
    return [json.loads(line) for line in lines[-limit:]]


if __name__ == "__main__":
    print("📋 Démo journal d'audit")
    log_access("alice", "read", "doc-42", "10.0.0.5", True)
    log_access("bob", "delete", "doc-99", "10.0.0.12", True)
    log_access("eve", "read", "doc-42", "10.0.0.99", False, "JWT invalide")

    print(f"  Entrées enregistrées dans {AUDIT_FILE}")
    for entry in read_audit_log():
        status = "OK" if entry["success"] else "REFUSÉ"
        print(f"  [{entry['timestamp']}] {entry['user_id']} {entry['action']} "
              f"{entry['doc_id']} — {status}")
