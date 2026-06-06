#!/usr/bin/env python3
"""Tests TP 7.1 — validation Document et UserPublic (5+ cas)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models.document import deserialize_document_v2, serialize_document, Document
from models.user import deserialize_user, UserPublic


def test_document_valid_minimal():
    doc = deserialize_document_v2('{"id":1,"title":"X","author":"Alice"}')
    assert doc.classification == "internal"
    assert doc.tags == []


def test_document_valid_full():
    raw = (
        '{"id":2,"title":"Rapport","author":"Bob","tags":["a"],'
        '"classification":"public","created_at":"2026-01-15T10:30:00Z"}'
    )
    doc = deserialize_document_v2(raw)
    assert doc.tags == ["a"]
    assert "_internal_score" not in serialize_document(doc)


def test_document_missing_field():
    try:
        deserialize_document_v2('{"id":1,"title":"X"}')
        assert False
    except ValueError as e:
        assert str(e) == "Payload invalide"


def test_document_bad_type():
    try:
        deserialize_document_v2('{"id":"x","title":"T","author":"A"}')
        assert False
    except ValueError:
        pass


def test_document_bad_allowlist():
    try:
        deserialize_document_v2('{"id":1,"title":"T","author":"A","classification":"top_secret"}')
        assert False
    except ValueError:
        pass


def test_document_unknown_field():
    try:
        deserialize_document_v2('{"id":1,"title":"T","author":"A","priority":"urgent"}')
        assert False
    except ValueError:
        pass


def test_user_valid():
    u = deserialize_user('{"username":"alice_d","display_name":"Alice","role":"editor"}')
    assert u.role == "editor"


def test_user_invalid_role():
    try:
        deserialize_user('{"username":"bob","display_name":"Bob","role":"superadmin"}')
        assert False
    except ValueError:
        pass


def run():
    tests = [
        test_document_valid_minimal,
        test_document_valid_full,
        test_document_missing_field,
        test_document_bad_type,
        test_document_bad_allowlist,
        test_document_unknown_field,
        test_user_valid,
        test_user_invalid_role,
    ]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"  ✅ {t.__name__}")
        except Exception as e:
            print(f"  ❌ {t.__name__}: {e}")
            failed += 1
    print(f"\n{len(tests) - failed}/{len(tests)} tests OK")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
