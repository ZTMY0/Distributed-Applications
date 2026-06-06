# Séance 7 — Sérialisation et Marshalling (Python)

Travaux pratiques pour le module **Applications Réparties et Cybersécurité**.

> **Documentation complète en français :** voir [`GUIDE.md`](GUIDE.md) — explication détaillée de tout le projet (live coding, TP guidé, lab sécurité, livrables).

## Structure

```
TP3/
├── seance7-serialisation-marshalling.html   # Cours complet (référence)
├── live_coding/           # Live coding (3 démonstrations)
│   ├── demo1_json_robuste.py
│   ├── demo2_xml_securise.py
│   ├── demo3_protobuf.py
│   └── document.proto
├── tp_guide/              # TP guidé — implémentation Python complète ⭐
│   ├── run.py             # Gateway + Wire Service
│   ├── demo.py            # Démo TP 7.1–7.4 + lab HMAC
│   ├── models/            # Document, UserPublic (validation)
│   ├── protobuf/          # Schéma + codec
│   └── services/          # Pipeline wire (Protobuf + HMAC)
├── livrables/             # Contrats, matrices, politiques
└── lab_securite/          # Threat modeling sérialisation
```

## Live coding — Lancer les exemples

```bash
cd live_coding

python demo1_json_robuste.py    # JSON + validation fail closed
python demo2_xml_securise.py    # XML défensif (stdlib)
python demo3_protobuf.py        # Protobuf vs JSON (taille)
```

### Protobuf avec protoc (optionnel)

```bash
pip install protobuf
protoc --python_out=. document.proto
python demo3_protobuf.py
```

Sans `protoc`, `document_codec.py` (stdlib) est utilisé automatiquement.

## TP Guidé

```bash
cd tp_guide
python run.py      # Terminal 1
python demo.py     # Terminal 2
```

Voir `tp_guide/README.md` pour l'architecture et les endpoints.

### Tests manuels rapides

```bash
# Health
curl http://127.0.0.1:8190/health

# Créer un document (avec auth)
curl -X POST http://127.0.0.1:8190/api/v1/documents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer secret-token-tp7" \
  -d '{"id":1,"title":"Test","author":"Alice","tags":["tp"],"classification":"internal"}'

# Payload invalide → 400
curl -X POST http://127.0.0.1:8190/api/v1/documents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer secret-token-tp7" \
  -d '{"id":1,"title":"X","author":"A","classification":"top_secret"}'
```

## Lab sécurité

Voir `lab_securite/lab_securite.md` : threat modeling du flux sérialisation, checklist baseline, incident « pickle sur endpoint public », démo HMAC tampering.

## Livrables

| Fichier | TP | Contenu |
|---------|-----|---------|
| `livrables/L1_contrat_json.md` | 7.1 | Contrat Document + UserPublic |
| `livrables/L2_versioning_matrice.md` | 7.2 | Matrice compatibilité v1/v2 |
| `livrables/L3_protobuf_comparatif.md` | 7.3 | Tableau JSON vs Protobuf |
| `livrables/L4_politique_pickle.md` | 7.4 | Politique sérialisation sûre |
