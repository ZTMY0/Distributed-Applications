"""Stockage en mémoire des documents validés."""

from dataclasses import asdict

_documents: dict[int, dict] = {}
_next_id = 1


def save_document(doc) -> dict:
    global _next_id
    data = asdict(doc)
    if doc.id <= 0:
        doc_id = _next_id
        _next_id += 1
        data["id"] = doc_id
    else:
        doc_id = doc.id
    _documents[doc_id] = data
    return data


def get_document(doc_id: int) -> dict | None:
    return _documents.get(doc_id)


def list_documents() -> list[dict]:
    return list(_documents.values())


def reset() -> None:
    global _next_id
    _documents.clear()
    _next_id = 1
