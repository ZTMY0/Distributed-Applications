# Lab Sécurité — STRIDE + Incident Response

**Système :** Gestion Documentaire Distribué  
**Durée :** 15–20 min

---

## 1. Threat Modeling STRIDE — Composant : API Gateway + Document Service

| Catégorie STRIDE | Applicable ? | Menace identifiée | Contrôle |
|------------------|--------------|-------------------|----------|
| **S** — Spoofing | ✅ Oui | Vol d'un token Bearer pour usurper l'identité d'un autre utilisateur | TLS, expiration courte des tokens, rotation, détection d'anomalies (IP inhabituelle) |
| **T** — Tampering | ✅ Oui | Modification du contenu d'un document en transit (MITM) ou altération du payload JSON (injection de rôle admin) | TLS obligatoire, validation stricte des champs (whitelist), AuthZ côté serveur (jamais faire confiance au rôle envoyé par le client) |
| **R** — Repudiation | ✅ Oui | Un utilisateur supprime un document et nie l'action | Audit logs immuables (append-only) avec user_id, timestamp, action, IP, X-Request-Id |
| **I** — Information Disclosure | ✅ Oui | Messages d'erreur révélant la stack interne ; énumération d'IDs séquentiels ; fuite de documents via search mal filtré | Messages génériques en prod, UUID v4, filtrage AuthZ dans Search Service |
| **D** — Denial of Service | ✅ Oui | Flood de `POST /documents` (upload massif) ou requêtes coûteuses sur `/search` | Rate limiting par IP/user, taille max payload, timeout serveur, WAF |
| **E** — Elevation of Privilege | ✅ Oui | Manipulation du JWT pour s'attribuer le rôle `admin` ; accès à `/admin/users` sans MFA | Signature JWT vérifiée côté serveur (clé secrète jamais côté client), AuthZ à chaque endpoint, MFA pour admin |

---

## 2. Checklist « API Security Baseline » — État du système

| # | Critère | Statut | Commentaire |
|---|---------|--------|-------------|
| 1 | TLS/HTTPS sur tous les endpoints (y compris internes) | ✅ Prévu | mTLS inter-services en prod |
| 2 | Auth requise sauf `/health` | ✅ Prévu | Login public, reste protégé |
| 3 | AuthZ vérifiée pour chaque opération | ✅ Prévu | Par service (propriétaire, rôles) |
| 4 | Validation d'entrée (type, longueur, format) | ✅ Prévu | Gateway + service |
| 5 | Rate limiting configuré | ✅ Prévu | Voir L3 |
| 6 | Pagination forcée sur les listes | ✅ Prévu | max 100/page |
| 7 | Messages d'erreur génériques en prod | ✅ Prévu | `request_id` pour support |
| 8 | Pas de secrets dans le code source | ⚠️ Live coding | Token en dur dans `server.py` (OK pour démo, interdit en prod) |
| 9 | Secrets via env / vault | ✅ Prévu prod | `VALID_TOKEN` → variable d'environnement |
| 10 | Rotation des secrets (90 jours) | ✅ Prévu | Procédure documentée |
| 11 | Audit logs (login, échecs, CRUD, admin) | ✅ Prévu | Voir L3 |
| 12 | Pas de données sensibles dans les logs | ✅ Prévu | Tokens masqués |
| 13 | Headers sécurité (nosniff, X-Frame-Options) | 🔲 À implémenter | Ajouter au gateway |
| 14 | UUIDs pour les identifiants | ✅ Prévu | UUID v4 |
| 15 | CORS restrictif | ✅ Prévu | Whitelist origines, pas de `*` |

---

## 3. Étude d'incident : « Token leaked »

**Scénario :** Un développeur a commité un `.env` contenant le token de service du Document Service dans un dépôt Git public. Le commit date de 3 heures.

### Plan de réponse (ordre d'exécution)

| # | Étape | Action concrète | Statut |
|---|-------|-----------------|--------|
| 1 | **Containment** | Révoquer immédiatement le token compromis via Auth Service (blacklist + invalidation) | 🔴 URGENT — première action |
| 2 | **Rotation** | Générer un nouveau token de service, déployer sur Document Service via vault/CI | Immédiat après révocation |
| 3 | **Audit** | Analyser les logs des 3 dernières heures : requêtes avec ce token, IPs sources, actions (GET/POST/DELETE) | Dans l'heure |
| 4 | **Évaluation d'impact** | Si accès suspects : identifier documents touchés, notifier utilisateurs (RGPD si données personnelles) | Selon résultat audit |
| 5 | **Nettoyage** | Supprimer `.env` du repo + réécrire l'historique Git (BFG Repo-Cleaner ou `git filter-repo`) | Après containment |
| 6 | **Prévention** | `.gitignore` pour `.env`, pre-commit hook (detect-secrets), scan CI (GitHub Secret Scanning, TruffleHog) | Dans la semaine |
| 7 | **Post-mortem** | Rapport blameless : timeline, cause racine, impact, actions correctives | Sous 48h |

### Points clés

- **Ne pas** se contenter de `git rm` : le secret reste dans l'historique.
- **Ne pas** attendre le nettoyage du repo pour révoquer : les bots scannent GitHub en continu.
- Priorité absolue : **révoquer le token** (réponse quiz Q9 du cours).

---

## 4. Synthèse STRIDE — Document Service seul

```
┌─────────────────────────────────────────────────────────┐
│                  Document Service                        │
├──────────┬──────────────────────────────────────────────┤
│ S        │ Token volé → AuthZ stricte par user_id       │
│ T        │ Payload modifié → validation + version lock  │
│ R        │ Suppression niée → audit log append-only     │
│ I        │ ID devinable → UUID v4                       │
│ D        │ Upload massif → rate limit + taille max      │
│ E        │ Rôle admin injecté → AuthZ serveur, pas client│
└──────────┴──────────────────────────────────────────────┘
```
