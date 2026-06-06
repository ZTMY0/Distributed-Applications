# Lab Sécurité — SGDD (Séance 5)

## 1. Threat Modeling STRIDE (simplifié)

Analyse des flux critiques du SGDD :

| Catégorie | Menace sur le SGDD | Impact | Mesure de mitigation |
|-----------|-------------------|--------|----------------------|
| **S**poofing | Attaquant forge un JWT avec rôle `admin` pour accéder à tous les documents | Accès non autorisé à données confidentielles | Signature JWT (RS256), clé privée dans Vault, vérification `aud`/`iss` à chaque service |
| **T**ampering | MITM modifie le contenu d'un document en transit Stockage→Client | Intégrité compromise, données falsifiées | TLS 1.3 bout-en-bout, checksums (SHA-256) stockés avec métadonnées |
| **R**epudiation | Utilisateur supprime un document et nie l'action | Impossible d'auditer, non-conformité RGPD | Logs d'audit immuables (WORM storage ou SIEM), horodatage signé |
| **I**nformation Disclosure | Tokens JWT ou contenu de documents dans les logs d'erreur | Fuite de secrets ou données personnelles | Masquage automatique, niveau log INFO en prod, pas de stack traces détaillées |
| **D**enial of Service | Flood sur `/upload` ou upload de fichiers de 10 Go | Service indisponible pour tous les utilisateurs | Rate limiting (Gateway + Stockage), quota taille fichier, autoscaling |
| **E**levation of Privilege | Utilisateur `reader` modifie les claims JWT pour devenir `writer` | Modification/suppression de documents | AuthZ côté serveur (rôles en DB, pas seulement dans le token), re-validation Auth pour actions sensibles |

### Flux analysé en détail : Upload de document

```
Client → [S: faux JWT] → Gateway → [T: MITM] → Stockage → [I: logs] → MinIO
```

Contrôles en chaîne : Gateway valide JWT → mTLS vers Stockage → Stockage vérifie permissions → chiffrement au repos MinIO → audit log sans contenu du fichier.

---

## 2. Checklist Zero Trust Readiness — Évaluation SGDD

| Principe | Statut | Commentaire / action |
|----------|--------|----------------------|
| AuthN à chaque service | Partiel → **À renforcer** | Gateway valide JWT ; **ajouter** validation dans Stockage et Recherche (pas seulement Gateway) |
| AuthZ granulaire | Partiel | Rôles globaux OK ; **ajouter** ACL par document (qui peut lire doc X) |
| Moindre privilège | Oui | DB par service ; Recherche sans accès écriture Stockage |
| Chiffrement en transit | Partiel | HTTPS client↔Gateway ; **déployer mTLS** inter-services en prod |
| Chiffrement au repos | Partiel | MinIO SSE ; **chiffrer** champs sensibles PostgreSQL (PII) |
| Segmentation réseau | Oui (cible prod) | DBs en sous-réseau privé, pas d'IP publique |
| Logs d'audit | Partiel | **Implémenter** journal structuré sur chaque accès document |
| Rotation des secrets | Non (dev) | **Vault + rotation 30 j** en prod ; procédure d'urgence documentée |
| Validation d'entrée | Partiel | Gateway valide ; **chaque service** doit re-valider (taille, type, schéma JSON) |
| Rate limiting | Partiel | Gateway uniquement ; **étendre** aux endpoints upload/search |
| Scan dépendances | Non | **pip-audit** en CI à chaque merge |
| Plan de réponse incident | Non | **Rédiger** runbook (voir section 3) |

**Score estimé : 5/12 pleinement conformes, 7 à compléter avant production.**

---

## 3. Scénario : compromission du service Stockage

### Réponse immédiate (Containment) — premières 15 minutes

1. **Isoler** le pod/VM Stockage du réseau (NetworkPolicy deny-all).
2. **Révoquer** credentials DB MongoDB et clés MinIO utilisées par ce service.
3. **Bloquer** au Gateway les routes `/documents/*` (mode dégradé).
4. **Alerter** l'équipe sécurité et activer la cellule de crise.

### Éradication — heures 1 à 24

1. Analyser logs : quand la compromission a commencé, quels documents lus/exfiltrés.
2. Identifier la CVE ou vecteur (injection, dépendance vulnérable, secret exposé).
3. Scanner les autres services (même image Docker ? même secret ?).
4. Vérifier intégrité MongoDB/MinIO (documents modifiés, nouveaux comptes admin).

### Recovery — jours 1 à 3

1. Redéployer Stockage depuis **image propre** (pas restaurer l'instance compromise).
2. **Rotation exhaustive** : JWT signing key, mTLS certs, DB passwords, API keys.
3. Restaurer données depuis backup **antérieur** à la compromission si altération détectée.
4. Réouverture progressive avec monitoring renforcé (anomalies upload, accès massifs).

### Post-mortem

- Timeline incident, données affectées, notification CNIL si données personnelles (72 h RGPD).
- Actions correctives : WAF règles upload, scan SAST, segmentation plus stricte, alertes sur exécution shell dans conteneur.

### Pourquoi la rotation des secrets est critique ici

L'attaquant sur Stockage a probablement lu : mot de passe MongoDB, clé d'accès MinIO, certificat mTLS client, éventuellement token de service vers Auth. **Sans rotation**, il peut se reconnecter à la DB ou s'authentifier comme Stockage même après patch du code. La rotation doit être **simultanée** sur tous les secrets du périmètre Stockage + secrets partagés (JWT issuer key si compromise possible).
