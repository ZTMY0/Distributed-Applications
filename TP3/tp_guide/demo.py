#!/usr/bin/env python3
"""Démo complète TP 7.1–7.4 + scénarios lab sécurité."""

import base64
import json
import urllib.request

from client import SerializationClient
from models.document import deserialize_document_v2, serialize_document
from protobuf.document_codec import Document, document_to_proto
from shared.hmac_signing import sign_bytes, verify_bytes
from shared import store


def section(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print("=" * 60)


def demo_tp71(client: SerializationClient):
    section("TP 7.1 — Contrat JSON + validation stricte")

    print("\n1. Document valide (v2)")
    status, data = client.create_document(
        {
            "id": 10,
            "title": "Rapport Q1",
            "author": "Alice Dupont",
            "tags": ["finance"],
            "classification": "confidential",
            "created_at": "2026-01-15T10:30:00Z",
        }
    )
    assert status == 201, data
    print(f"   ✅ créé id={data['id']}, wire={data.get('wire_size')} octets protobuf")

    print("\n2. UserPublic valide")
    status, user = client.validate_user(
        {"username": "alice_d", "display_name": "Alice Dupont", "role": "editor"}
    )
    assert status == 200 and user["valid"]
    print("   ✅ UserPublic accepté")

    print("\n3. Rejet — classification hors allowlist")
    status, err = client.create_document(
        {"id": 11, "title": "X", "author": "A", "classification": "top_secret"}
    )
    assert status == 400
    print(f"   ✅ rejeté : {err.get('message')}")

    print("\n4. Rejet — champ inconnu (fail closed)")
    status, err = client.create_document(
        {"id": 12, "title": "X", "author": "A", "is_admin": True}
    )
    assert status == 400
    print(f"   ✅ injection champ refusée : {err.get('message')}")

    print("\n5. Rejet — type erroné")
    status, err = client.create_document({"id": "abc", "title": "X", "author": "A"})
    assert status == 400
    print(f"   ✅ type confusion rejetée")


def demo_tp72(client: SerializationClient):
    section("TP 7.2 — Versioning JSON v1/v2")

    print("\n1. Payload v1 lu par lecteur v2 (défauts)")
    status, data = client.create_document(
        {"id": 20, "title": "Doc v1", "author": "Bob"},
        schema_version="v2",
    )
    assert status == 201
    print(f"   ✅ v1→v2 : id={data['id']}")

    print("\n2. Lecteur v1 strict (ignore champs v2 si présents côté client)")
    from models.document import deserialize_document_v1

    doc_v1 = deserialize_document_v1(
        '{"id":21,"title":"Y","author":"C","tags":[],"classification":"public"}'
    )
    print(f"   ✅ lecteur v1 : {doc_v1.title} (tags/classification ignorés)")


def demo_tp73():
    section("TP 7.3 — Protobuf vs JSON")

    doc = deserialize_document_v2(
        '{"id":30,"title":"Protobuf test","author":"Carol","tags":["tp"],"classification":"internal"}'
    )
    pb = document_to_proto(doc)
    wire = pb.SerializeToString()
    json_bytes = serialize_document(doc).encode()

    print(f"\n   JSON  : {len(json_bytes)} octets")
    print(f"   Proto : {len(wire)} octets")
    print(f"   Ratio : ~{len(json_bytes) / len(wire):.1f}×")

    pb2 = Document()
    pb2.ParseFromString(wire)
    pb2.priority = "high"
    v2_wire = pb2.SerializeToString()
    reader = Document()
    reader.ParseFromString(v2_wire)
    print(f"   ✅ compatibilité arrière : priority={reader.priority!r}")


def demo_tp74_lab(client: SerializationClient):
    section("TP 7.4 + Lab — Politique pickle & HMAC")

    print("\n1. Pipeline encode → signature HMAC")
    payload = {
        "id": 40,
        "title": "HMAC demo",
        "author": "Dave",
        "tags": ["security"],
        "classification": "secret",
    }
    status, created = client.create_document(payload)
    assert status == 201
    sig = created.get("signature", "")

    # Récupérer wire_b64 via wire service direct
    req = urllib.request.Request(
        "http://127.0.0.1:8121/internal/encode",
        data=json.dumps({"format": "json", "payload": serialize_document(deserialize_document_v2(json.dumps(payload)))}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        wire_resp = json.loads(resp.read())
    wire_b64 = wire_resp["wire_b64"]
    signature = wire_resp["signature"]
    print(f"   ✅ signature={signature[:16]}…")

    print("\n2. Vérification intégrité OK")
    wire_bytes = base64.b64decode(wire_b64)
    assert verify_bytes(wire_bytes, signature)
    status, ok = client.demo_tamper(wire_b64, signature, tamper=False)
    assert status == 200 and ok.get("verified")
    print("   ✅ HMAC valide — décodage autorisé")

    print("\n3. Tampering détecté (Lab)")
    status, fail = client.demo_tamper(wire_b64, signature, tamper=True)
    assert status == 403
    print(f"   ✅ altération détectée : {fail.get('message')}")

    print("\n4. Politique : pickle interdit sur réseau")
    from shared.security import reject_unsafe_format

    try:
        reject_unsafe_format("pickle")
        assert False
    except ValueError:
        print("   ✅ pickle rejeté sur entrée réseau")


def main():
    store.reset()
    client = SerializationClient()

    print("Vérification /health…")
    status, health = client.health()
    if status != 200:
        print("❌ Gateway non disponible. Lancez : python run.py")
        return

    demo_tp71(client)
    demo_tp72(client)
    demo_tp73()
    demo_tp74_lab(client)

    section("Synthèse")
    print("\n✅ Tous les scénarios TP 7.1–7.4 + lab HMAC passés.")
    print("   Livrables : ../livrables/")
    print("   Lab sécurité : ../lab_securite/lab_securite.md")


if __name__ == "__main__":
    main()
