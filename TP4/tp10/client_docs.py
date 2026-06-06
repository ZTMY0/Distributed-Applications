"""Client consommateur du DocumentService TP10 avec gestion d'erreurs."""

import Pyro5.api

SERVICE_NAME = "tp10.documents.service"
VALID_TOKEN = "secret-tp10-2024"


def safe_call(label: str, callback):
    """Exécute un appel distant et affiche le résultat ou l'erreur."""
    print(f"\n--- {label} ---")
    try:
        result = callback()
        print(f"✅ Succès : {result}")
    except Exception as exc:
        print(f"❌ Erreur : {type(exc).__name__}: {exc}")


def main():
    ns = Pyro5.api.locate_ns()
    uri = ns.lookup(SERVICE_NAME)

    with Pyro5.api.Proxy(uri) as docs:
        docs._pyroTimeout = 5

        safe_call(
            "list_documents()",
            lambda: docs.list_documents(VALID_TOKEN),
        )

        safe_call(
            'get_document_content("doc_001")',
            lambda: docs.get_document_content("doc_001", VALID_TOKEN),
        )

        safe_call(
            'get_document_content("doc_999") — inexistant',
            lambda: docs.get_document_content("doc_999", VALID_TOKEN),
        )

        safe_call(
            'get_document_content("../../etc") — path traversal',
            lambda: docs.get_document_content("../../etc", VALID_TOKEN),
        )

        safe_call(
            "get_document_content(12345) — mauvais type",
            lambda: docs.get_document_content(12345, VALID_TOKEN),
        )

        safe_call(
            'get_document_content("") — chaîne vide',
            lambda: docs.get_document_content("", VALID_TOKEN),
        )

        safe_call(
            'get_document_content("doc;DROP") — injection',
            lambda: docs.get_document_content("doc;DROP", VALID_TOKEN),
        )

        safe_call(
            "get_document_content sans token valide",
            lambda: docs.get_document_content("doc_001", "token-faux"),
        )


if __name__ == "__main__":
    main()
