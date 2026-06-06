# TP Guidé — Pipeline Sérialisation Distribué

Implémentation Python complète du TP Séance 7 (bibliothèque standard + codec Protobuf intégré).

## Architecture

```
Client (client.py)
    │  JSON + Bearer token
    ▼
API Gateway :8190  (gateway.py)
    │  TP 7.1/7.2 validation JSON
    │  limite taille, fail closed
    ▼
Wire Service :8121  (services/wire.py)
    │  JSON → Protobuf (TP 7.3)
    │  HMAC signature (Lab sécurité)
    ▼
Stockage en mémoire (shared/store.py)
```

## Démarrage

```bash
cd tp_guide
python run.py
```

**Token :** `Bearer secret-token-tp7`

## Démo

```bash
# Terminal 1
python run.py

# Terminal 2
python demo.py      # TP 7.1–7.4 + lab HMAC
python client.py    # test rapide
python tests/test_models.py
```

## Ce qui est implémenté

### TP 7.1 — Contrat JSON + validation
- `models/document.py` — Document avec validation exhaustive
- `models/user.py` — UserPublic (username, display_name, role)
- Exclusion champs sensibles, fail closed, messages génériques

### TP 7.2 — Versioning JSON
- `deserialize_document_v1()` / `deserialize_document_v2()`
- Header `X-Schema-Version`
- Champs inconnus refusés (matrice L2)

### TP 7.3 — Protobuf
- `protobuf/document.proto` + `document_codec.py`
- Pipeline encode JSON → Protobuf via Wire Service
- Comparaison tailles JSON vs Protobuf dans `demo.py`

### TP 7.4 + Lab Sécurité
- Politique pickle (`shared/security.py`)
- HMAC intégrité (`shared/hmac_signing.py`)
- Endpoint `/api/v1/demo/tamper` — détection altération

## Endpoints

| Méthode | Path | Auth | Description |
|---------|------|------|-------------|
| GET | `/health` | Non | Santé gateway |
| POST | `/api/v1/documents` | Oui | Créer document (validation + wire) |
| GET | `/api/v1/documents` | Non | Lister documents |
| GET | `/api/v1/documents/{id}` | Non | Détail document |
| POST | `/api/v1/users/validate` | Non | Valider UserPublic |
| POST | `/api/v1/demo/tamper` | Non | Démo HMAC (lab) |

## Livrables

Voir `../livrables/L1_…` à `L4_…` et `../lab_securite/lab_securite.md`.
