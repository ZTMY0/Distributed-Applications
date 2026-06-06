# TP5.1 — Schématisation d'architecture distribuée (SGDD)

## Architecture logique

```
                    ┌─────────────┐
                    │   Client    │
                    │  (navigateur│
                    │   / API)    │
                    └──────┬──────┘
                           │ HTTPS
                           ▼
                    ┌─────────────┐
                    │ API Gateway │  ← rate limiting, validation JWT, routage
                    └──────┬──────┘
           ┌───────────────┼───────────────┐
           │               │               │
           ▼               ▼               ▼
    ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
    │Auth Service │ │  Stockage   │ │  Recherche  │
    │  (JWT/RBAC) │ │   Service   │ │   Service   │
    └──────┬──────┘ └──────┬──────┘ └──────┬──────┘
           │               │               │
           ▼               ▼               ▼
    ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
    │ PostgreSQL  │ │ MinIO +     │ │Elasticsearch│
    │ (users/roles)│ │ MongoDB     │ │  (index)    │
    └─────────────┘ └──────┬──────┘ └─────────────┘
                           │
                           │ événement "document.uploaded"
                           ▼
                    ┌─────────────┐     ┌─────────────┐
                    │ File messages│────▶│ Notification│
                    │ (RabbitMQ)  │     │   Service   │
                    └─────────────┘     └─────────────┘
```

### Services identifiés (6)

| Service | Frontière / responsabilité |
|---------|--------------------------|
| **API Gateway** | Point d'entrée unique, TLS termination, rate limiting |
| **Auth Service** | Login, émission JWT, rôles (reader/writer/admin) |
| **Stockage Service** | Upload/download, métadonnées, stockage objet |
| **Recherche Service** | Indexation plein texte, requêtes de recherche |
| **Notification Service** | Alertes email/webhook après upload ou partage |
| **Bases de données** | Une DB par service (pattern database-per-service) |

### Protocoles de communication

| Paire | Protocole | Justification |
|-------|-----------|---------------|
| Client → Gateway | HTTPS REST | Standard, compatible navigateurs |
| Gateway → Auth/Stockage/Recherche | HTTP REST interne (mTLS) | Synchrone pour les opérations utilisateur |
| Stockage → File messages | AMQP (RabbitMQ) | Découplage indexation / notifications |
| Recherche ← File messages | AMQP (consumer) | Indexation asynchrone après upload |

### Appels parallélisables

- Lors d'un **upload** : Auth (synchrone) puis Stockage (synchrone) ; Recherche et Notification en **asynchrone** via file.
- Lors d'une **recherche** : Auth + Recherche peuvent être séquentiels (Auth d'abord), pas de parallélisme utile.

### Chemins critiques (latence)

| Opération | Chemin critique | Latence estimée |
|-----------|-----------------|-----------------|
| Upload | Client → Gateway → Auth → Stockage → réponse | ~300–800 ms (synchrone) |
| Download | Client → Gateway → Auth → Stockage → fichier | ~200–600 ms |
| Recherche | Client → Gateway → Auth → Recherche → résultats | ~150–400 ms |

---

## Architecture physique (production)

```
┌─────────────────────────────────────────────────────────────────┐
│  Zone DMZ (réseau public)                                       │
│  ┌──────────────┐  ┌──────────────┐                             │
│  │ Load Balancer│  │ API Gateway  │ ×2 (HA)                     │
│  └──────────────┘  └──────────────┘                             │
└────────────────────────────┬────────────────────────────────────┘
                             │ réseau privé applicatif
┌────────────────────────────┴────────────────────────────────────┐
│  Zone services (Kubernetes / VMs)                               │
│  Auth×2  Stockage×3  Recherche×2  Notification×1  RabbitMQ×3    │
└────────────────────────────┬────────────────────────────────────┘
                             │ réseau privé données (non exposé)
┌────────────────────────────┴────────────────────────────────────┐
│  Zone données                                                   │
│  PostgreSQL (répliqué)  MongoDB  MinIO  Elasticsearch  Redis    │
└─────────────────────────────────────────────────────────────────┘
```

- **Co-localisation dev** : tous les services sur une machine (Docker Compose).
- **Production** : chaque service sur des pods/conteneurs distincts ; DBs sur sous-réseau isolé sans accès Internet.

---

## Description et justification (8 lignes)

L'architecture microservices a été retenue pour le SGDD car elle permet de scaler indépendamment le Stockage (pics d'upload) et la Recherche (charge CPU indexation), tout en isolant les pannes. Le pattern **database-per-service** évite le couplage fort et respecte le moindre privilège : Recherche n'accède pas directement aux fichiers bruts. L'**API Gateway** centralise l'authentification initiale et le rate limiting, mais chaque service re-vérifie le JWT (Zero Trust). L'**indexation asynchrone** via RabbitMQ accepte une cohérence éventuelle : un document peut apparaître en recherche quelques secondes après l'upload, ce qui est acceptable pour ce cas d'usage. En production, la **segmentation réseau** place les bases hors DMZ ; le **mTLS** protège les flux inter-services.
