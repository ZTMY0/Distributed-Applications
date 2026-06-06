"""Drapeaux de simulation partagés entre processus (fichier JSON)."""

import json
from pathlib import Path

FLAGS_FILE = Path(__file__).resolve().parent.parent / ".chaos_flags.json"

DEFAULTS = {
    "document_latency_seconds": 0,
    "search_fail_every_n": 0,
}


def read_flags() -> dict:
    if not FLAGS_FILE.exists():
        return dict(DEFAULTS)
    try:
        data = json.loads(FLAGS_FILE.read_text())
        return {**DEFAULTS, **data}
    except (json.JSONDecodeError, OSError):
        return dict(DEFAULTS)


def write_flags(**kwargs) -> None:
    flags = read_flags()
    flags.update(kwargs)
    FLAGS_FILE.write_text(json.dumps(flags, indent=2))


def reset_flags() -> None:
    write_flags(**DEFAULTS)
