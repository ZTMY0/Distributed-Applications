# L3 — Protobuf Python (TP 7.3)

## Fichiers

- Schéma : `tp_guide/protobuf/document.proto`
- Codec : `tp_guide/protobuf/document_codec.py` (stdlib) ou `document_pb2.py` (généré par protoc)
- Live coding : `live_coding/demo3_protobuf.py`

## Compilation (si protoc installé)

```bash
pip install protobuf
protoc --python_out=tp_guide/protobuf tp_guide/protobuf/document.proto
```

## Tableau comparatif (mesures type)

| Critère | JSON | Protobuf | Commentaire |
|---------|------|----------|-------------|
| Taille payload (octets) | ~120 | ~45 | Ratio ~2.5–3× plus compact |
| Lisibilité | Excellente (texte) | Nulle (binaire) | JSON pour debug, Protobuf pour perf |
| Validation de types | Manuelle (code) | Schéma `.proto` | Protobuf garantit structure binaire |
| Compatibilité ajout champ | Manuelle (défauts) | Native (champs numérotés) | Champ 6 `priority` ignoré par lecteur sans ce champ |
| Tooling nécessaire | Aucun (stdlib) | protoc + runtime | Coût initial plus élevé |

## Test compatibilité arrière

1. Encoder un `Document` v2 avec `priority="high"`
2. Décoder avec le même schéma — champs 1–5 lisibles
3. Un lecteur qui n'accède qu'à id/title/author fonctionne sans erreur

## Pipeline distribué

Gateway valide JSON → Wire Service encode Protobuf → HMAC signe les bytes → stockage.
