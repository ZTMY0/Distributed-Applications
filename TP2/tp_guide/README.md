# TP Guidé — Système de Gestion Documentaire Distribué

Implémentation Python complète du TP Séance 6 (bibliothèque standard uniquement).

## Architecture

```
Client (client.py)
    │  timeout + retry + Idempotency-Key
    ▼
API Gateway :8190  (gateway.py)
    │  auth, rate limiting, audit logs
    ├── Auth Service :8111      login, verify, logout
    ├── Document Service :8112  CRUD + idempotence
    └── Search Service :8113    recherche textuelle
```

## Démarrage

```bash
cd tp_guide
python run.py
```

**Comptes de test :**

| User | Password | Rôles |
|------|----------|-------|
| editor | editorpass | editor |
| admin | adminpass1 | admin, editor |
| reader | readerpass | reader |

## Démo

```bash
# Terminal 1
python run.py

# Terminal 2
python demo.py      # parcours complet + scénarios S1/S2/S3
python client.py    # test rapide
```

## Ce qui est implémenté

### TP 6.1 — Contrat d'API
- Tous les endpoints `/api/v1/` (auth, documents CRUD, search)
- Pagination, codes d'erreur HTTP, versioning
- `Idempotency-Key` sur POST documents
- Optimistic locking (`version`) sur PUT

### TP 6.2 — Fiabilité client
- Politiques par opération dans `shared/reliability.py`
- Client avec retry + backoff + jitter (`client.py`)
- Scénarios démo : latence (S1), 503 intermittent (S2), double-clic (S3)
- Cache fallback local pour S1/S2

### TP 6.3 + Lab Sécurité
- Rate limiting (login, search, documents, global)
- Audit logs (`shared/security.py`)
- AuthZ par rôle (reader / editor / admin)
- Tokens avec expiration et révocation (logout)
- STRIDE et incident response documentés dans `../lab_securite/`
