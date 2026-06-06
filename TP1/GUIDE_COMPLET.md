# Guide complet — Séance 5 : Applications distribuées et cybersécurité

Ce document explique **tout le contenu pratique** de la séance 5 : le live coding Python, le TP guidé sur le SGDD (Système de Gestion Documentaire Distribué) et le lab sécurité exécutable. Il sert de support pour l'animateur et les étudiants.

---

## Table des matières

1. [Vue d'ensemble](#1-vue-densemble)
2. [Structure du projet](#2-structure-du-projet)
3. [Live Coding Python](#3-live-coding-python)
4. [TP Guidé — Projet fil rouge SGDD](#4-tp-guidé--projet-fil-rouge-sgdd)
5. [Lab Sécurité — Code exécutable](#5-lab-sécurité--code-exécutable)
6. [Méthode STRIDE appliquée au SGDD](#6-méthode-stride-appliquée-au-sgdd)
7. [Checklist Zero Trust](#7-checklist-zero-trust)
8. [Scénario d'incident — Compromission Stockage](#8-scénario-dincident--compromission-stockage)
9. [Synthèse pédagogique](#9-synthèse-pédagogique)

---

## 1. Vue d'ensemble

La séance 5 couvre trois blocs complémentaires :

| Bloc | Durée | Objectif |
|------|-------|----------|
| **Live Coding** | ~30 min | Comprendre latence, timeout, retry et parallélisme en Python |
| **TP Guidé** | 90 min | Concevoir l'architecture SGDD (schéma, défis distribués, sécurité) |
| **Lab Sécurité** | 30 min | Threat modeling STRIDE, Zero Trust, réponse à incident |

Le fil rouge est le **SGDD** : un système de gestion documentaire distribué avec API Gateway, services Auth/Stockage/Recherche/Notification, et bases de données dédiées par service.

---

## 2. Structure du projet

```
TP1/
├── live_coding/              # Exemples Python du cours
│   ├── serveur.py            # Mini serveur HTTP JSON
│   ├── client.py             # Client avec timeout
│   ├── retry_backoff.py      # Retry + backoff exponentiel
│   ├── appels_async.py       # Séquentiel vs parallèle (asyncio)
│   └── run_live_coding.py    # Menu interactif
│
├── lab_securite/             # Démos sécurité exécutables
│   ├── jwt_utils.py          # Création/vérification JWT (stdlib)
│   ├── serveur_vulnerable.py # Serveur SANS auth (port 8770)
│   ├── serveur_secure.py     # Serveur AVEC auth (port 8771)
│   ├── client_attaque.py     # Simulation attaques STRIDE
│   ├── rate_limiter.py       # Protection DoS
│   ├── masquage_logs.py      # Protection fuite de données
│   ├── audit_log.py          # Journal d'audit immuable
│   ├── simulation_incident.py# Réponse à incident
│   └── run_lab.py            # Menu interactif
│
├── livrables/                # Réponses rédigées du TP
│   ├── TP5_1_architecture.md
│   ├── TP5_2_defis_distribues.md
│   ├── TP5_3_cartographie_securite.md
│   └── lab_securite.md
│
├── seance 5.html             # Support de cours interactif
└── GUIDE_COMPLET.md          # Ce document
```

**Prérequis** : Python 3.10+ (stdlib uniquement, aucune dépendance externe).

---

## 3. Live Coding Python

### 3.1 Lancer les démos

```bash
cd live_coding
python3 run_live_coding.py
```

Ou manuellement dans **deux terminaux** :

```bash
# Terminal A — serveur
python3 serveur.py

# Terminal B — client puis retry
python3 client.py
python3 retry_backoff.py
python3 appels_async.py
```

### 3.2 Exemple 1 — Serveur et client HTTP (`serveur.py` + `client.py`)

**Concept enseigné** : la latence réseau est **imprévisible** et il faut toujours configurer un **timeout**.

Le serveur simule une latence aléatoire entre 0 et 2 secondes avec `time.sleep()`. Le client coupe la connexion après **1,5 seconde**.

**Observation attendue** : sur 5 appels à `/documents/1`, certains réussissent (latence < 1,5 s), d'autres échouent en timeout.

**Point sécurité** : le serveur n'a **aucune authentification** — c'est volontaire. Tout le monde peut lire tous les documents. Ce point sera corrigé dans le lab sécurité.

### 3.3 Exemple 2 — Retry avec backoff exponentiel (`retry_backoff.py`)

**Concept enseigné** : quand un appel échoue (timeout, erreur 5xx), on **réessaie** en espaçant les tentatives.

Stratégie :
- Tentative 1 : immédiate
- Tentative 2 : attendre ~0,5 s (+ jitter aléatoire)
- Tentative 3 : attendre ~1,0 s
- Tentative 4 : attendre ~2,0 s

Le **jitter** (variation aléatoire) évite le « thundering herd » : si 1000 clients retentent exactement au même moment, le serveur reçoit 1000 requêtes simultanées et peut re-crasher.

### 3.4 Exemple 3 — Appels asynchrones (`appels_async.py`)

**Concept enseigné** : paralléliser les appels **indépendants** réduit la latence perçue.

| Mode | Services appelés | Temps total |
|------|------------------|-------------|
| Séquentiel | Auth (0,5 s) → Stockage (0,8 s) → Recherche (0,3 s) | **~1,6 s** |
| Parallèle (`asyncio.gather`) | Les 3 en même temps | **~0,8 s** |

Gain de 50 % avec seulement 3 services. Le gain augmente avec le nombre de services indépendants.

### 3.5 Trio indispensable en distribué

> **Timeout + Retry + Idempotence** — sans eux, les pannes transitoires deviennent des pannes permanentes ou des doublons (ex. double débit si retry sans `idempotency_key`).

---

## 4. TP Guidé — Projet fil rouge SGDD

Le TP est découpé en trois parties de 30 minutes. Les livrables rédigés se trouvent dans `livrables/`.

### 4.1 TP5.1 — Schématisation d'architecture (`TP5_1_architecture.md`)

**Objectif** : concevoir l'architecture logique et physique du SGDD.

Composants identifiés :
- **API Gateway** : point d'entrée, TLS, rate limiting, validation JWT
- **Auth Service** : login, émission JWT, rôles (reader/writer/admin)
- **Stockage Service** : upload/download, métadonnées, MinIO + MongoDB
- **Recherche Service** : indexation plein texte (Elasticsearch)
- **Notification Service** : alertes asynchrones via RabbitMQ

Principe clé : **database-per-service** — chaque microservice possède sa propre base de données.

### 4.2 TP5.2 — Analyse des défis distribués (`TP5_2_defis_distribues.md`)

**Objectif** : identifier les risques concrets et proposer des solutions.

Exemples analysés :
- **Auth** : SPOF → réplication + cache JWT au Gateway
- **Stockage → Recherche** : cohérence éventuelle → file de messages RabbitMQ
- **Gateway** : SPOF → HA derrière load balancer
- **CAP** : en partition réseau, privilégier cohérence pour Auth

Chaque solution introduit un **trade-off** documenté (ex. cache JWT = délai de révocation).

### 4.3 TP5.3 — Cartographie des surfaces d'attaque (`TP5_3_cartographie_securite.md`)

**Objectif** : produire une matrice surface → menace → contrôle → priorité.

Surfaces critiques :
- API externe (DDoS, injection)
- Inter-services (MITM, usurpation)
- Bases de données (SQL injection)
- Upload de fichiers (malware, path traversal)
- Secrets (fuite dans le code source)

---

## 5. Lab Sécurité — Code exécutable

Le lab transforme les concepts théoriques en **démos Python exécutables** qui illustrent STRIDE et Zero Trust.

### 5.1 Lancer le lab

```bash
cd lab_securite
python3 run_lab.py
```

### 5.2 Démo 1 — Rate limiter (`rate_limiter.py`)

**Menace STRIDE** : **D**enial of Service (flood sur `/upload`).

Implémente une fenêtre glissante : max 3 requêtes par client sur 5 secondes. Au-delà → HTTP 429.

```bash
python3 rate_limiter.py
```

### 5.3 Démo 2 — Masquage des logs (`masquage_logs.py`)

**Menace STRIDE** : **I**nformation Disclosure (tokens JWT ou mots de passe dans les logs).

Masque automatiquement :
- Les JWT (`eyJ...` → `[JWT_MASQUÉ]`)
- Les mots de passe/secrets (`password=...` → `password=[MASQUÉ]`)
- Les numéros de carte bancaire

```bash
python3 masquage_logs.py
```

### 5.4 Démo 3 — Journal d'audit (`audit_log.py`)

**Menace STRIDE** : **R**epudiation (l'utilisateur nie avoir supprimé un document).

Écrit un fichier **append-only** `audit.jsonl` avec : timestamp, user_id, action, doc_id, IP, succès/échec.

```bash
python3 audit_log.py
```

### 5.5 Démo 4 — Serveur vulnérable vs sécurisé

**Menaces STRIDE** : **S**poofing et **E**levation of Privilege.

#### Terminal A — serveur vulnérable (port 8770)

```bash
python3 serveur_vulnerable.py
```

Aucune authentification : n'importe qui accède aux documents confidentiels.

#### Terminal B — serveur sécurisé (port 8771)

```bash
python3 serveur_secure.py
```

Contrôles Zero Trust implémentés :
| Contrôle | Implémentation |
|----------|----------------|
| AuthN | Vérification JWT (signature HMAC-SHA256, expiration, issuer) |
| AuthZ | Rôles reader/writer/admin avec permissions granulaires |
| Rate limiting | 10 req / 10 s par IP |
| Audit | Chaque accès journalisé dans `audit.jsonl` |
| Moindre privilège | `reader` ne peut pas lire les documents confidentiels |

#### Terminal C — simulation d'attaques

```bash
python3 client_attaque.py
```

Scénarios testés :
1. Accès sans token → **401** (serveur sécurisé) vs **200** (serveur vulnérable)
2. JWT forgé avec mauvais secret → **403**
3. JWT altéré (role reader→admin, signature invalide) → **403**
4. JWT légitime admin → **200** (accès autorisé)

### 5.6 Démo 5 — Simulation d'incident (`simulation_incident.py`)

**Scénario** : le service Stockage est compromis (RCE).

```bash
python3 simulation_incident.py
```

Parcourt les 4 phases : Containment → Éradication → Recovery → Post-mortem.

---

## 6. Méthode STRIDE appliquée au SGDD

STRIDE est une méthode de threat modeling qui classe les menaces en 6 catégories :

| Lettre | Menace | Question | Exemple SGDD | Démo dans le code |
|--------|--------|----------|--------------|-------------------|
| **S** | Spoofing | Peut-on usurper une identité ? | Faux JWT admin | `client_attaque.py` |
| **T** | Tampering | Peut-on altérer des données ? | MITM sur transfert document | TLS/mTLS (théorique) |
| **R** | Repudiation | Peut-on nier une action ? | Suppression sans trace | `audit_log.py` |
| **I** | Information Disclosure | Fuite de données ? | JWT dans les logs | `masquage_logs.py` |
| **D** | Denial of Service | Rendre indisponible ? | Flood sur `/upload` | `rate_limiter.py` |
| **E** | Elevation of Privilege | Obtenir plus de droits ? | Modifier role dans JWT | `client_attaque.py` |

Le livrable détaillé se trouve dans `livrables/lab_securite.md`.

---

## 7. Checklist Zero Trust

Zero Trust = **aucun composant n'est fiable par défaut**, même à l'intérieur du réseau.

| Principe | Statut SGDD | Action |
|----------|-------------|--------|
| AuthN à chaque service | Partiel | Valider JWT dans Stockage et Recherche, pas seulement Gateway |
| AuthZ granulaire | Partiel | ACL par document |
| Moindre privilège | Oui | DB par service, Recherche sans écriture Stockage |
| Chiffrement en transit | Partiel | HTTPS client↔Gateway ; déployer mTLS inter-services |
| Chiffrement au repos | Partiel | MinIO SSE ; chiffrer PII en PostgreSQL |
| Segmentation réseau | Oui (cible prod) | DBs en sous-réseau privé |
| Logs d'audit | Partiel | Journal structuré sur chaque accès document |
| Rotation des secrets | Non (dev) | Vault + rotation 30 j en prod |
| Validation d'entrée | Partiel | Chaque service re-valide (taille, type, schéma) |
| Rate limiting | Partiel | Gateway + endpoints upload/search |
| Scan dépendances | Non | `pip-audit` en CI |
| Plan de réponse incident | Non | Runbook documenté |

**Score estimé** : 5/12 pleinement conformes, 7 à compléter avant production.

Le code du lab implémente concrètement 4 de ces principes (AuthN, AuthZ, rate limiting, audit).

---

## 8. Scénario d'incident — Compromission Stockage

### Phase 1 — Containment (0-15 min)

1. Isoler le pod Stockage (NetworkPolicy deny-all)
2. Révoquer credentials MongoDB et clés MinIO
3. Bloquer `/documents/*` au Gateway (mode dégradé)
4. Alerter l'équipe sécurité

**Objectif** : empêcher la propagation latérale.

### Phase 2 — Éradication (1-24 h)

1. Analyser les logs (quand, comment, quelles données)
2. Identifier la CVE ou le vecteur
3. Scanner les autres services
4. Vérifier l'intégrité MongoDB/MinIO

### Phase 3 — Recovery (1-3 jours)

1. Redéployer depuis image **propre** (pas l'instance compromise)
2. **Rotation exhaustive** : JWT, mTLS, DB passwords, API keys
3. Restaurer backup antérieur à la compromission si besoin
4. Réouverture progressive + monitoring 48-72 h

### Phase 4 — Post-mortem

- Timeline, données affectées, notification CNIL (72 h RGPD)
- Actions correctives : WAF, SAST, segmentation

### Pourquoi la rotation des secrets est critique

Quand un service est compromis, l'attaquant récupère **tous les secrets** : mot de passe DB, clé JWT, certificat mTLS. Même après patch et redéploiement, **sans rotation** il peut toujours les utiliser. La rotation doit être **immédiate et exhaustive**.

---

## 9. Synthèse pédagogique

### Les 10 points essentiels de la séance

1. Un système distribué = plusieurs composants sur plusieurs machines, communication par messages.
2. Pas d'horloge globale : utiliser horloges logiques ou NTP.
3. Les pannes sont partielles : un composant peut tomber sans que les autres le sachent.
4. Théorème CAP : en partition, choisir entre cohérence et disponibilité.
5. Trois architectures : Client-Serveur, Peer-to-Peer, Microservices.
6. **Timeout + Retry + Idempotence** : le trio indispensable.
7. La surface d'attaque croît avec le nombre de services.
8. **Zero Trust** : AuthN/AuthZ à chaque service, moindre privilège, chiffrement partout.
9. Patterns de résilience : cache, réplication, file de messages, circuit breaker — chacun a des trade-offs.
10. La sécurité est **by design** : threat modeling et plan d'incident dès l'architecture.

### Enchaînement recommandé pour l'animateur

```
1. Live coding (30 min)
   serveur.py → client.py → retry_backoff.py → appels_async.py

2. TP guidé (90 min)
   TP5.1 architecture → TP5.2 défis → TP5.3 sécurité

3. Lab sécurité (30 min)
   rate_limiter → masquage_logs → audit_log
   serveur_vulnerable + serveur_secure + client_attaque
   simulation_incident
```

### Commandes rapides

```bash
# Live coding
cd live_coding && python3 run_live_coding.py

# Lab sécurité
cd lab_securite && python3 run_lab.py

# Attaque JWT (serveurs requis dans 2 terminaux)
python3 serveur_vulnerable.py   # port 8770
python3 serveur_secure.py       # port 8771
python3 client_attaque.py       # dans un 3e terminal
```

---

*Document généré pour la Séance 5 — Module Applications Réparties et Cybersécurité.*
