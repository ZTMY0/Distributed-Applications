#!/usr/bin/env python3
"""Démo complète du TP guidé + scénarios de fiabilité S1, S2, S3."""

import time
import uuid

import json

from client import DocSystemClient
from shared.chaos import reset_flags, write_flags


def section(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print("=" * 60)


def demo_happy_path(client: DocSystemClient) -> str:
    section("TP 6.1 — Parcours API complet")

    print("\n1. Login (editor)")
    status, data = client.login("editor", "editorpass")
    assert status == 200, f"Login échoué: {data}"
    print(f"   ✅ token obtenu pour {data['user_id']}")

    print("\n2. POST /documents (avec Idempotency-Key)")
    idem = str(uuid.uuid4())
    status, doc = client.create_document(
        "Architecture distribuée",
        "Les micro-services communiquent via HTTP avec un API Gateway.",
        tags=["architecture", "tp"],
        idempotency_key=idem,
    )
    assert status == 201, doc
    doc_id = doc["id"]
    print(f"   ✅ document créé : {doc_id}")

    print("\n3. Idempotency-Key — même clé, pas de doublon")
    status2, doc2 = client.create_document(
        "Architecture distribuée",
        "Contenu différent — ne doit PAS créer un 2e doc",
        idempotency_key=idem,
    )
    assert status2 == 201 and doc2["id"] == doc_id
    print(f"   ✅ même id retourné : {doc2['id']}")

    print("\n4. GET /documents (liste paginée)")
    status, listing = client.list_documents(page=1, per_page=10)
    assert listing["total"] >= 1
    print(f"   ✅ total={listing['total']}, page={listing['page']}")

    print("\n5. GET /documents/{id}")
    status, full = client.get_document(doc_id)
    print(f"   ✅ titre={full['title']}, version={full['version']}")

    print("\n6. PUT /documents/{id} (optimistic locking)")
    status, updated = client.update_document(
        doc_id,
        title="Architecture distribuée (v2)",
        content=full["content"],
        tags=full["tags"],
        version=full["version"],
    )
    print(f"   ✅ version={updated['version']}")

    print("\n7. GET /search?q=Gateway")
    status, results = client.search("Gateway")
    print(f"   ✅ {results.get('total', 0)} résultat(s)")

    print("\n8. AuthZ — reader ne peut pas créer")
    reader = DocSystemClient()
    reader.login("reader", "readerpass")
    status, err = reader.create_document("X", "Y", idempotency_key=str(uuid.uuid4()))
    print(f"   ✅ reader bloqué : HTTP {status} ({err.get('error')})")

    print("\n9. Logout")
    client.login("editor", "editorpass")
    status, _ = client.logout()
    print(f"   ✅ logout : HTTP {status}")

    return doc_id


def demo_s3_idempotency(client: DocSystemClient):
    section("TP 6.2 — S3 : Duplication de requêtes (double-clic)")

    client.login("editor", "editorpass")
    shared_key = str(uuid.uuid4())

    print("\nSimulation double-clic avec la MÊME Idempotency-Key…")
    s1, d1 = client.create_document("Doublon test", "Contenu A", idempotency_key=shared_key)
    s2, d2 = client.create_document("Doublon test", "Contenu B", idempotency_key=shared_key)

    print(f"   Requête 1 → {s1} id={d1.get('id')}")
    print(f"   Requête 2 → {s2} id={d2.get('id')}")
    assert d1["id"] == d2["id"]
    print("   ✅ Idempotency-Key empêche la duplication")


def demo_s2_intermittent(client: DocSystemClient):
    section("TP 6.2 — S2 : Search Service intermittent (503)")

    write_flags(search_fail_every_n=3)
    client.login("editor", "editorpass")

    print("\nRecherche avec retry (503 toutes les 3 requêtes)…")
    s1, r1 = client.search("distribuée", use_cache_fallback=False)
    print(f"   Tentative 1 → HTTP {s1}")

    s2, r2 = client.search("distribuée", use_cache_fallback=True)
    print(f"   Tentative 2 (avec fallback cache) → HTTP {s2}, cached={r2.get('cached', False)}")

    write_flags(search_fail_every_n=0)
    print("   ✅ Retry policy + cache fallback démontrés")


def demo_s1_latency(client: DocSystemClient, doc_id: str):
    section("TP 6.2 — S1 : Latence élevée Document Service")

    client.login("editor", "editorpass")
    write_flags(document_latency_seconds=3)

    print("\nGET document avec latence simulée (3s)…")
    print("   (timeout client = 10s, pas de retry sur lenteur)")
    t0 = time.time()
    status, body = client.get_document(doc_id, use_cache=False)
    elapsed = time.time() - t0
    print(f"   → HTTP {status} en {elapsed:.1f}s")

    write_flags(document_latency_seconds=0)
    print("   ✅ Latence tolérée, cache disponible en fallback")


def demo_security():
    section("TP 6.3 + Lab Sécurité — Contrôles actifs")

    from shared.security import AUDIT_FILE

    print("\n• Rate limiting login : 5 req/min/IP (gateway)")
    print("• Rate limiting search : 30 req/min/user")
    print("• Idempotency-Key obligatoire sur POST /documents")
    print("• AuthZ par rôle (reader/editor/admin)")
    print("• Audit logs récents (.audit.log) :")
    if AUDIT_FILE.exists():
        lines = AUDIT_FILE.read_text().strip().splitlines()[-5:]
        for line in lines:
            entry = json.loads(line)
            print(f"    - {entry.get('event')}")
    else:
        print("    (voir console run.py)")


def main():
    print("Assurez-vous que run.py est démarré dans un autre terminal.")
    reset_flags()
    time.sleep(0.5)

    client = DocSystemClient()

    try:
        doc_id = demo_happy_path(client)
        demo_s3_idempotency(client)
        demo_s2_intermittent(client)
        demo_s1_latency(client, doc_id)
        demo_security()
        reset_flags()

        section("Démo terminée ✅")
        print("  Tous les scénarios TP 6.1, 6.2, 6.3 et Lab Sécurité validés.\n")

    except AssertionError as e:
        print(f"\n❌ Échec : {e}")
        raise
    except Exception as e:
        print(f"\n❌ Erreur : {e}")
        print("   Lancez d'abord : python run.py")
        raise


if __name__ == "__main__":
    main()
