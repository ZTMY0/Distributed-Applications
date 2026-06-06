# TP5.3 — Cartographie des surfaces d'attaque (SGDD)

## Matrice de sécurité

| Surface d'attaque | Menace principale | Contrôle proposé | Priorité |
|-------------------|-------------------|------------------|----------|
| API externe (Gateway) | DDoS, injection, brute force auth | Rate limiting, WAF, validation entrée, lockout après N échecs | Critique |
| Inter-services (Auth↔Stockage) | MITM, usurpation d'identité de service | mTLS, vérification d'audience JWT, service mesh (Istio/Linkerd) | Critique |
| Base de données (PostgreSQL) | SQL injection, accès non autorisé | Requêtes paramétrées, credentials en Vault, réseau privé uniquement | Critique |
| Administration | Accès non autorisé au monitoring/déploiement | VPN obligatoire, MFA, RBAC admin séparé des rôles métier | Élevée |
| Logs | Fuite de données sensibles dans les logs | Masquage PII/tokens, accès restreint (SIEM), rétention limitée | Élevée |
| Secrets (clés API, certificats) | Fuite dans le code source ou variables d'env | HashiCorp Vault, rotation automatique 30 j, scan CI/CD (git-secrets) | Critique |
| Dépendances (pip) | Supply chain attack (paquet malveillant) | pip-audit, lock files (requirements.txt figé), SBOM, review des updates | Moyenne |
| Upload de fichiers (Stockage) | Malware, path traversal, déni de service (fichiers énormes) | Scan antivirus, limite taille/type MIME, stockage hors webroot, quotas par utilisateur | Critique |
| Cache Redis | Accès non autorisé aux tokens ou sessions en cache | Redis AUTH, réseau privé, TTL courts, pas de données sensibles en clair | Élevée |

## Principes Zero Trust appliqués

1. **Ne jamais faire confiance au réseau interne** : mTLS entre tous les services, même « derrière le firewall ».
2. **AuthZ granulaire** : le service Stockage vérifie que le JWT autorise la lecture du document demandé (pas seulement « utilisateur connecté »).
3. **Moindre privilège** : comptes DB dédiés par service avec droits minimaux (Recherche = lecture seule sur son index).
4. **Audit** : chaque accès document journalisé (user_id, doc_id, action, IP, timestamp) pour conformité RGPD.
