# L3 — Matrice de sécurité API

**Système :** Gestion Documentaire Distribué

---

## Mécanisme de token

| Aspect | Décision |
|--------|----------|
| **Génération** | JWT signé (HS256 en dev, RS256 en prod) ou token opaque aléatoire (256 bits, `secrets.token_urlsafe(32)`). Durée de vie : **1h** (access token), **7j** (refresh token). |
| **Transmission** | Header `Authorization: Bearer <token>`. Jamais en query string ni dans le body. HTTPS obligatoire. |
| **Vérification** | API Gateway appelle `GET /api/v1/auth/verify` (ou vérifie la signature JWT localement avec la clé publique). Cache de vérification 30s par token. |
| **Invalidation** | `POST /auth/logout` → blacklist du token (Redis, TTL = temps restant avant expiration). Expiration automatique. Révocation d'urgence via admin (invalider tous les tokens d'un user). |

---

## Placement des contrôles

| Contrôle | Gateway | Service | Justification |
|----------|---------|---------|---------------|
| Validation d'entrée (format, taille) | ✅ Première ligne | ✅ Règles métier | Gateway filtre le grossier (taille, Content-Type) ; le service valide la logique métier |
| Rate limiting | ✅ Global + par endpoint | ❌ | Point unique d'entrée, compteurs centralisés (Redis) |
| AuthN (token) | ✅ | ✅ (inter-service) | Gateway pour clients externes ; chaque service pour appels internes (Zero Trust) |
| AuthZ (rôles) | ✅ Routes publiques | ✅ Données | Le Document Service connaît la propriété des documents |
| Audit logs | ✅ Accès gateway | ✅ Actions métier | Corrélation via `X-Request-Id` |

### Rate limiting recommandé

| Endpoint | Seuil | Fenêtre |
|----------|-------|---------|
| `POST /auth/login` | 5 req | 1 min / IP |
| `GET /auth/verify` | 100 req | 1 min / token |
| `POST /documents` | 20 req | 1 min / user |
| `GET /documents` | 60 req | 1 min / user |
| `GET /search` | 30 req | 1 min / user |
| Global (tous endpoints) | 200 req | 1 min / IP |

### Audit logs — événements obligatoires

- Login réussi / échoué (IP, username, timestamp)
- Logout / révocation de token
- Création / modification / suppression de document (user_id, doc_id, action)
- Accès refusé (403) — tentative d'accès non autorisé
- Actions admin (création user, changement de rôle, purge)
- **Ne jamais logger** : mots de passe, tokens complets (masquer : `tok_***abc`)

---

## Matrice Surface → Menace → Contrôle

| Surface | Menace principale | Contrôle proposé | Priorité |
|---------|-------------------|------------------|----------|
| API publique — `/auth/login` | Brute force sur credentials | Rate limiting (5 tentatives/min/IP), verrouillage progressif, logs | 🔴 Critique |
| API publique — `/documents` (POST) | Injection JSON, upload malveillant | Validation stricte, taille max (1 Mo), Content-Type vérifié, sanitization | 🔴 Critique |
| API publique — `/search` | DDoS applicatif (requêtes coûteuses) | Rate limiting (30 req/min/user), pagination obligatoire, timeout serveur 5s | 🟠 Élevée |
| API publique — tous endpoints | MITM, interception de tokens | TLS 1.2+ obligatoire, HSTS, pas de mixed content | 🔴 Critique |
| API publique — `/documents/{id}` (GET) | IDOR (accès document d'un autre user) | AuthZ par propriétaire/rôle, UUID v4 non prédictibles | 🔴 Critique |
| API publique — erreurs 5xx | Information disclosure (stack traces) | Messages génériques en prod, stack traces uniquement en logs serveur | 🟠 Élevée |
| Inter-services — auth ↔ documents | Mouvement latéral, usurpation de service | mTLS ou tokens de service à courte durée de vie (5 min) | 🟠 Élevée |
| Inter-services — tous | Replay de requêtes internes | Nonces + timestamps + fenêtre de validité (60s) | 🟡 Moyenne |
| Inter-services — documents ↔ search | Fuite de documents non autorisés | Search filtre par `user_id` / ACL, pas d'indexation sans vérification AuthZ | 🔴 Critique |
| Admin — gestion utilisateurs | Accès non autorisé, élévation de privilèges | AuthZ stricte (rôle admin), MFA obligatoire, audit log renforcé | 🔴 Critique |
| Admin — endpoints stats / debug | Fuite d'informations sensibles | Non exposés en production ou protégés par réseau privé + auth | 🟠 Élevée |
| Admin — révocation tokens | Déni de service (révoquer tous les tokens) | Rate limiting admin, confirmation double pour actions destructives | 🟡 Moyenne |
| Stockage — base de données | Accès direct DB, exfiltration | Chiffrement au repos (AES-256), credentials en vault, pas d'accès réseau public | 🔴 Critique |
