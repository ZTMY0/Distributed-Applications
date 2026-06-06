"""Client pour DocumentService — démo live coding."""

import Pyro5.api


def main():
    ns = Pyro5.api.locate_ns()
    uri = ns.lookup("bank.documents.service")

    with Pyro5.api.Proxy(uri) as doc_service:
        docs = doc_service.list_documents()
        print(f"Documents disponibles : {docs}")

        content = doc_service.get_document_content("doc_001")
        print(f"Contenu doc_001 : {content}")


if __name__ == "__main__":
    main()
