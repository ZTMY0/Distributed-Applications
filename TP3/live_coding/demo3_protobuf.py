"""Démo 3 — Protobuf en Python — Séance 7 live coding."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import document_pb2  # type: ignore  # noqa: F401 — généré par protoc
except ImportError:
    import document_codec as document_pb2  # noqa: F401

Document = document_pb2.Document


def main() -> None:
    doc = Document()
    doc.id = 42
    doc.title = "Rapport Q1"
    doc.author = "Alice"
    doc.tags.append("finance")
    doc.tags.append("interne")
    doc.classification = "confidential"

    binary_data = doc.SerializeToString()
    print(f"Taille Protobuf : {len(binary_data)} octets")

    doc2 = Document()
    doc2.ParseFromString(binary_data)
    print(f"Titre : {doc2.title}")
    print(f"Tags : {list(doc2.tags)}")

    json_data = json.dumps(
        {
            "id": 42,
            "title": "Rapport Q1",
            "author": "Alice",
            "tags": ["finance", "interne"],
            "classification": "confidential",
        },
        ensure_ascii=False,
    ).encode("utf-8")
    print(f"Taille JSON : {len(json_data)} octets")
    ratio = len(json_data) / len(binary_data)
    print(f"Ratio : Protobuf est ~{ratio:.1f}× plus petit")

    # Compatibilité v2 → lecteur v1 (ignore classification)
    print(f"ID: {doc2.id}, Title: {doc2.title}, Author: {doc2.author}")

    # Ajout champ priority (v2+)
    doc.priority = "high"
    v2_data = doc.SerializeToString()
    doc_v1_reader = Document()
    doc_v1_reader.ParseFromString(v2_data)
    print(f"Lecteur v1 lit v2 : id={doc_v1_reader.id}, priority ignoré OK")


if __name__ == "__main__":
    main()
