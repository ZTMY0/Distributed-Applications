# L1 — Contrat d'API

**Système :** Gestion Documentaire Distribué  
**Version :** `/api/v1/`  
**Headers requis (tous endpoints sauf `/health` et `/auth/login`) :**

| Header | Obligatoire | Description |
|--------|-------------|-------------|
| `Authorization` | Oui | `Bearer <token>` — JWT ou token opaque |
| `Content-Type` | Oui (POST/PUT) | `application/json` |
| `X-Request-Id` | Recommandé | UUID v4 pour traçabilité (correlation ID) |
| `Idempotency-Key` | Oui (POST non idempotent) | UUID v4 côté client |

---

## Contrat d'API complet

| Endpoint | Méthode | Entrée (JSON / params) | Sortie (JSON) | Erreurs | Idempotent ? | Sécurité |
|----------|---------|------------------------|---------------|---------|--------------|----------|
| `/api/v1/auth/login` | `POST` | `{"username": str (3-64), "password": str (8-128)}` | `{"token": str, "expires_at": str (ISO8601), "user_id": str}` | 400 (champs manquants/invalides), 401 (credentials invalides), 429 (brute force) | ⚠️ Non (génère un token) | Rate limiting strict (5 req/min/IP), TLS, message d'erreur générique unique |
| `/api/v1/auth/verify` | `GET` | Header: `Authorization: Bearer <token>` | `{"valid": bool, "user_id": str, "roles": [str]}` | 401 (token invalide/expiré) | ✅ Oui | Appel inter-service, cache court (30s) côté gateway |
| `/api/v1/auth/logout` | `POST` | Header: `Authorization: Bearer <token>` | `204 No Content` | 401 (token invalide) | ✅ Oui | Invalidation du token côté serveur (blacklist Redis), audit log |
| `/api/v1/documents` | `POST` | `{"title": str (1-200), "content": str (1-1Mo), "tags": [str] (max 20)}` + header `Idempotency-Key` | `{"id": str (UUID), "title": str, "created_at": str}` | 400 (validation), 401, 403, 409 (clé idempotence dupliquée), 413 (trop gros) | ❌ Non → `Idempotency-Key` obligatoire | AuthN + AuthZ (rôle éditeur+), validation stricte, taille max |
| `/api/v1/documents` | `GET` | Query: `page` (int ≥1), `per_page` (int 1-100), `sort` (created_at\|title), `order` (asc\|desc), `tag` (str, optionnel) | `{"data": [...], "total": int, "page": int, "per_page": int}` | 400 (params invalides), 401 | ✅ Oui | AuthN, pagination forcée (max 100/page) |
| `/api/v1/documents/{id}` | `GET` | Path: `id` (UUID v4) | `{"id": str, "title": str, "content": str, "tags": [str], "created_at": str, "updated_at": str}` | 401, 403, 404 | ✅ Oui | AuthN + AuthZ (propriétaire ou rôle lecteur) |
| `/api/v1/documents/{id}` | `PUT` | `{"title": str, "content": str, "tags": [str], "version": int}` | `{"id": str, "title": str, "updated_at": str, "version": int}` | 400, 401, 403, 404, 409 (conflit version) | ✅ Oui | AuthN + AuthZ (propriétaire ou éditeur), optimistic locking via `version` |
| `/api/v1/documents/{id}` | `DELETE` | Path: `id` (UUID v4) | `204 No Content` | 401, 403, 404 | ✅ Oui | AuthN + AuthZ (propriétaire ou admin), audit log obligatoire |
| `/api/v1/search` | `GET` | Query: `q` (str 1-500), `page`, `per_page` (max 50), `tag`, `date_from`, `date_to` (ISO8601) | `{"results": [{"id": str, "title": str, "snippet": str, "score": float}], "total": int, "page": int}` | 400 (query vide/trop longue), 401, 429 | ✅ Oui | AuthN, rate limiting (30 req/min/user), résultats filtrés par AuthZ |
| `/health` | `GET` | — | `{"status": "ok", "timestamp": str, "services": {...}}` | — | ✅ Oui | Pas d'auth, pas de données sensibles, rate limiting léger |

---

## Pagination

Tous les endpoints de liste (`GET /documents`, `GET /search`) :

- `page` : numéro de page, défaut `1`
- `per_page` : éléments par page, défaut `20`, **maximum imposé côté serveur** (100 pour documents, 50 pour search)
- Réponse inclut toujours `total`, `page`, `per_page`

---

## Gestion de l'idempotence

| Opération | Mécanisme |
|-----------|-----------|
| `POST /documents` | Header `Idempotency-Key` (UUID). Si la clé existe déjà → retourner la réponse originale (201) sans recréer |
| `POST /auth/login` | Pas de retry automatique côté client. Double-clic → deux tokens (acceptable, expiration gère le surplus) |
| `PUT /documents/{id}` | Idempotent par nature (même état final). Version optimistic locking pour éviter les écrasements |
| `DELETE /documents/{id}` | Idempotent (supprimer un doc déjà supprimé → 404, pas d'effet de bord) |

---

## Codes d'erreur — format standard

```json
{
  "error": "validation_error",
  "message": "Description lisible pour le client",
  "request_id": "uuid-du-X-Request-Id"
}
```

| Code | Usage |
|------|-------|
| 400 | Payload invalide, paramètres incorrects |
| 401 | Non authentifié |
| 403 | Authentifié mais non autorisé |
| 404 | Ressource inexistante |
| 409 | Conflit (version, idempotency key) |
| 413 | Payload trop volumineux |
| 429 | Rate limiting |
| 500 | Erreur interne (message générique en production) |
| 503 | Service temporairement indisponible |
