# TP5.2 — Analyse des défis distribués (SGDD)

## Tableau d'analyse

| Composant | Défi | Risque concret | Proposition de solution |
|-----------|------|----------------|-------------------------|
| **Auth Service** | Disponibilité | Si Auth tombe, personne ne peut se connecter → tout le système est bloqué | Réplication (2+ instances), cache de validation JWT côté API Gateway (TTL court), circuit breaker si Auth injoignable |
| **Stockage Service** | Cohérence | Un document uploadé mais pas encore indexé → invisible en recherche | File de messages pour synchronisation Stockage→Recherche ; cohérence éventuelle acceptable avec statut « en cours d'indexation » |
| **Recherche Service** | Latence | L'indexation de gros documents peut être lente, bloquant le retour à l'utilisateur | Indexation asynchrone (consumer RabbitMQ), cache Redis des requêtes fréquentes, pagination des résultats |
| **API Gateway** | Tolérance aux pannes / SPOF | Si le Gateway unique tombe, plus aucun accès externe | Déploiement HA (2+ instances derrière load balancer), health checks, failover automatique |
| **Notification Service** | Couplage temporel | Si Notification est lent, ne pas bloquer l'upload | Communication asynchrone uniquement (Pub/Sub) ; pas sur le chemin critique ; file avec retry et dead-letter queue |
| **Bases de données (PostgreSQL)** | Partition réseau (CAP) | En cas de partition, choix entre cohérence des rôles et disponibilité du login | Réplication synchrone pour les données critiques (rôles) ; en partition, privilégier cohérence pour Auth (refuser login ambigu) |
| **Stockage objet (MinIO)** | Durabilité | Perte de disque ou corruption → documents irrécupérables | Réplication multi-nœuds MinIO, backups quotidiens, checksums à l'upload |

## Trade-offs argumentés

- **Cache JWT au Gateway** : réduit la charge sur Auth et améliore la latence, mais introduit un délai de révocation (tokens révoqués encore valides jusqu'à expiration du cache). Acceptable avec TTL ≤ 5 min.
- **Cohérence éventuelle recherche** : l'utilisateur voit parfois un document avant qu'il soit cherchable ; préférable à bloquer l'upload 30 s le temps d'indexer.
- **Circuit breaker** : évite la cascade si Stockage est down, mais les uploads échouent immédiatement — mode dégradé avec message explicite à l'utilisateur.
