# L2 — Politiques de fiabilité côté client

**Système :** Gestion Documentaire Distribué  
**Client :** Application web / mobile appelant l'API Gateway

---

## Politiques par service

| Service / Opération | Timeout | Max retries | Base delay | Max delay | Jitter | Codes retryables | Idempotency key |
|---------------------|---------|-------------|------------|-----------|--------|------------------|-----------------|
| Auth — login | 5s | 1 | 1s | 5s | Oui | 502, 503, 504 | Non |
| Auth — verify | 3s | 2 | 0.5s | 4s | Oui | 502, 503, 504 | Non (lecture) |
| Auth — logout | 5s | 1 | 1s | 5s | Oui | 502, 503, 504 | Oui (idempotent) |
| Documents — GET (list/detail) | 10s | 2 | 1s | 8s | Oui | 500, 502, 503, 504 | Non (lecture) |
| Documents — POST (create) | 15s | **0** (pas de retry auto) | — | — | — | — | **Oui** (UUID client) |
| Documents — PUT (update) | 15s | 1 | 1s | 8s | Oui | 502, 503, 504 | Non (idempotent par sémantique PUT) |
| Documents — DELETE | 10s | 1 | 1s | 5s | Oui | 502, 503, 504 | Non (idempotent) |
| Search — query | 8s | 2 | 1s | 6s | Oui | 502, 503 | Non (lecture) |

### Justifications des timeouts

- **Auth verify (3s)** : appelé à chaque requête via le gateway, doit être rapide pour ne pas bloquer l'UX.
- **Auth login (5s)** : opération ponctuelle, inclut hash bcrypt côté serveur.
- **Documents GET (10s)** : lecture potentiellement lourde (gros documents), mais inférieur au timeout gateway (30s).
- **Documents POST (15s)** : création + indexation search en async ; laisser le temps au pipeline complet.
- **Search (8s)** : requêtes full-text coûteuses ; timeout plus court pour proposer un fallback cache.

### Politique de retry globale

- **4xx (sauf 429)** : jamais retenter → erreur client ou auth.
- **429** : respecter `Retry-After` header, puis retenter une fois.
- **5xx / erreur réseau** : retry avec backoff exponentiel + full jitter.
- **POST non idempotent** : jamais de retry automatique sans `Idempotency-Key`.

---

## Analyse des scénarios

| Scénario | Risque principal | Politique appliquée | Justification |
|----------|------------------|---------------------|---------------|
| **S1 — Latence élevée** (Document Service : 8-15s au lieu de 200ms) | **UX dégradée** : spinner infini, frustration utilisateur. **Risque système** : threads/connexions client bloqués, épuisement du pool HTTP, effet domino si le client retente en boucle. | 1) Timeout client à **10s** sur les GET documents. 2) **Pas de retry** sur timeout (le serveur peut encore traiter la requête). 3) Afficher un message « Service lent, réessayez » + bouton manuel. 4) **Fallback** : afficher le document depuis le cache local (IndexedDB) si disponible. | Un retry sur une requête lente aggrave le problème (double charge sur une DB déjà surchargée). Le timeout libère la ressource côté client. Le cache local permet une UX dégradée mais fonctionnelle. |
| **S2 — Serveur intermittent** (Search Service : 503 1/3 requêtes, rolling update) | **Résultats de recherche manquants** : l'utilisateur croit qu'il n'y a pas de documents. **Risque système** : si tous les clients retentent simultanément à la reprise, **retry storm** surcharge le service en redémarrage. | 1) Retry automatique : **max 3 tentatives** sur 502/503/504. 2) Backoff exponentiel : base 1s, max 6s, **full jitter**. 3) **Circuit breaker** côté gateway après 5 échecs consécutifs (30s en open). 4) **Fallback** : afficher les derniers résultats en cache + bandeau « Résultats potentiellement incomplets ». | Les 503 pendant un rolling update sont **transitoires** et **idempotents** (GET search). Le backoff + jitter évite que tous les clients frappent le pod qui vient de démarrer. Le circuit breaker protège le service en reprise. |
| **S3 — Duplication de requêtes** (double-clic POST /documents, réseau lent) | **Données dupliquées** : deux documents identiques créés. **Risque métier** : confusion, stockage gaspillé, indexation search en double. **Risque si retry aveugle** : un retry automatique sur timeout POST aggrave le problème. | 1) **Idempotency-Key** (UUID) générée au premier clic, réutilisée pour toute tentative. 2) **Désactiver le bouton** « Créer » après le premier clic (UI). 3) **Zéro retry automatique** sur POST. 4) Côté serveur : si la clé existe → retourner le document existant (201 ou 200). | Seule combinaison UI + Idempotency-Key garantit l'exactly-once semantics côté utilisateur. Le retry automatique sur POST est dangereux car on ne sait pas si le serveur a traité la requête avant que la réponse se perde. |

---

## Fallbacks identifiés

| Situation | Fallback possible | Implémentation |
|-----------|-------------------|----------------|
| Search indisponible | Résultats en cache (dernière recherche) | Cache client TTL 5 min |
| Document GET timeout | Version locale (IndexedDB / cache app) | Sync offline-first |
| Auth verify échoue (503) | Token en cache local avec expiration | JWT décodé côté client (exp claim), re-vérification différée |
| Liste documents indisponible | Page en cache + indicateur « données non à jour » | Service Worker cache |

---

## Diagramme de décision (résumé)

```
Échec requête
├── 4xx (sauf 429) → NE PAS retenter
├── 429 → Attendre Retry-After → 1 retry
├── 5xx / réseau
│   ├── Opération idempotente (GET) → retry backoff + jitter (max N)
│   └── POST non idempotent → NE PAS retenter (sauf Idempotency-Key)
└── Timeout → NE PAS retenter POST ; retenter GET si idempotent
```
