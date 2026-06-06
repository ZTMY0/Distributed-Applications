# Guide complet — Séance 7 : Sérialisation et Marshalling (Python)

**Module :** Applications Réparties et Cybersécurité  
**Référence cours :** `seance7-serialisation-marshalling.html`

Ce document explique en détail tout ce qui a été implémenté dans ce dépôt : les démonstrations live coding, le TP guidé, le lab sécurité et les livrables associés.

---

## Table des matières

1. [Objectifs de la séance](#1-objectifs-de-la-séance)
2. [Structure du projet](#2-structure-du-projet)
3. [Concepts clés](#3-concepts-clés)
4. [Live coding — les 3 démonstrations](#4-live-coding--les-3-démonstrations)
5. [TP guidé — architecture du pipeline](#5-tp-guidé--architecture-du-pipeline)
6. [TP 7.1 — Contrat JSON et validation stricte](#6-tp-71--contrat-json-et-validation-stricte)
7. [TP 7.2 — Versioning JSON](#7-tp-72--versioning-json)
8. [TP 7.3 — Protobuf en Python](#8-tp-73--protobuf-en-python)
9. [TP 7.4 — Politique de sérialisation sûre](#9-tp-74--politique-de-sérialisation-sûre)
10. [Lab sécurité — Threat modeling](#10-lab-sécurité--threat-modeling)
11. [Livrables documentaires](#11-livrables-documentaires)
12. [Comment tout lancer](#12-comment-tout-lancer)
13. [Récapitulatif des fichiers](#13-récapitulatif-des-fichiers)

---

## 1. Objectifs de la séance

La séance 7 aborde la **sérialisation** (conversion objet → bytes) et la **désérialisation** (bytes → objet) dans un contexte d'applications distribuées. L'enjeu cybersécurité est central : **qui contrôle les bytes reçus, et que peut-il nous faire exécuter ?**

À l'issue de ce TP, vous devez être capable de :

- Distinguer les formats texte (JSON, XML) et binaire (Protobuf)
- Implémenter une validation stricte avec approche **fail closed**
- Gérer l'évolution des contrats de données (versioning v1 → v2)
- Comprendre pourquoi `pickle` est dangereux sur entrée réseau
- Modéliser les menaces sur un flux de sérialisation et appliquer des contrôles (HMAC, allowlist, limites de taille)

---

## 2. Structure du projet

```
TP3/
├── seance7-serialisation-marshalling.html   # Cours HTML (référence pédagogique)
├── GUIDE.md                                 # Ce document
├── README.md                                # Aide-mémoire rapide
│
├── live_coding/                             # Démonstrations du cours (section 9)
│   ├── demo1_json_robuste.py
│   ├── demo2_xml_securise.py
│   ├── demo3_protobuf.py
│   ├── document.proto
│   └── document_codec.py                  # Codec Protobuf stdlib (sans protoc)
│
├── tp_guide/                                # Implémentation complète du TP (section 10)
│   ├── run.py                               # Démarre Gateway + Wire Service
│   ├── demo.py                              # Parcours automatisé TP 7.1 → 7.4 + lab
│   ├── client.py                            # Client HTTP minimal
│   ├── gateway.py                           # API Gateway (validation JSON)
│   ├── models/
│   │   ├── document.py                      # TP 7.1 + 7.2
│   │   └── user.py                          # TP 7.1 UserPublic
│   ├── services/
│   │   └── wire.py                          # Pipeline Protobuf + HMAC
│   ├── protobuf/
│   │   ├── document.proto                   # Schéma TP 7.3
│   │   └── document_codec.py
│   ├── shared/
│   │   ├── validation_helpers.py
│   │   ├── hmac_signing.py
│   │   ├── security.py
│   │   ├── http_helpers.py
│   │   └── store.py
│   └── tests/
│       └── test_models.py
│
├── livrables/                               # Documents de rendu
│   ├── L1_contrat_json.md
│   ├── L2_versioning_matrice.md
│   ├── L3_protobuf_comparatif.md
│   └── L4_politique_pickle.md
│
└── lab_securite/
    └── lab_securite.md                      # Threat modeling (section 11)
```

---

## 3. Concepts clés

### Sérialisation vs contrat

Le **format** (JSON) n'est pas le **contrat** (schéma attendu). Deux services qui échangent du JSON peuvent être incompatibles si leurs contrats diffèrent. La sécurité repose sur le **code de validation**, pas sur le format lui-même.

### Fail closed

En cas de doute ou d'anomalie lors de la validation, le système **refuse** l'entrée plutôt que de l'accepter. Un faux positif (rejet d'une requête légitime) est préférable à un faux négatif (acceptation d'un payload malveillant).

### Erreurs sûres

- **Côté client :** message générique (`"Payload invalide"`)
- **Côté serveur :** détail technique dans les logs (`logging.warning`)

Cela évite la fuite d'informations sur la structure interne.

### Formats inertes vs exécutables

| Format | Entrée non fiable | Raison |
|--------|-------------------|--------|
| JSON + validation | ✅ Autorisé | Format inerte, pas d'exécution de code |
| Protobuf + schéma | ✅ Autorisé | Binaire strict, typé par `.proto` |
| XML (defused) | ⚠️ Avec précautions | Risques XXE, bombes XML |
| pickle, yaml.load(), eval() | ❌ Interdit | Exécution de code possible à la désérialisation |

---

## 4. Live coding — les 3 démonstrations

Les scripts du dossier `live_coding/` reprennent fidèlement les démonstrations de la section 9 du cours HTML.

### 4.1 Démo 1 — JSON robuste (`demo1_json_robuste.py`)

**Objectif :** montrer une sérialisation/désérialisation JSON sécurisée avec la bibliothèque standard.

**Ce que fait le code :**

1. Définit une `@dataclass Document` avec un champ sensible `_internal_score`
2. **Sérialise** en excluant les champs privés (`EXCLUDED_FIELDS`) → le score interne ne fuite pas
3. **Désérialise** avec validation exhaustive :
   - Parsing JSON (gestion `JSONDecodeError`)
   - Vérification que la racine est un `dict`
   - Champs obligatoires (`id`, `title`, `author`)
   - Types stricts (`isinstance`, pas de coercition)
   - Longueurs max (`MAX_TITLE_LEN`, `MAX_TAGS`)
   - Allowlist pour `classification`
4. En cas d'erreur → `ValueError("Payload invalide")` + log détaillé

```bash
cd live_coding
python3 demo1_json_robuste.py
```

**Points pédagogiques :**
- Exclusion des champs sensibles à la sérialisation
- Validation en profondeur, pas seulement au parsing JSON
- Pattern fail closed

---

### 4.2 Démo 2 — XML défensif (`demo2_xml_securise.py`)

**Objectif :** parser du XML de métadonnées de manière défensive (stdlib `xml.etree.ElementTree`).

**Contrôles de sécurité implémentés :**

| # | Contrôle | Pourquoi |
|---|----------|----------|
| 1 | Limite de taille (`MAX_XML_SIZE = 1 Mo`) | Prévenir les bombes XML (expansion d'entités) |
| 2 | Rejet de `<!DOCTYPE>` et `<!ENTITY>` | Défense contre XXE (XML External Entity) |
| 3 | Parsing avec gestion `ParseError` | Erreur générique côté appelant |
| 4 | Extraction par allowlist (`EXPECTED_FIELDS`) | Ignorer les éléments non prévus |
| 5 | Champs obligatoires (`id`, `title`) | Fail closed si incomplet |

```bash
python3 demo2_xml_securise.py
```

**En production :** utiliser `defusedxml.ElementTree` plutôt que le parseur stdlib pour les données non fiables.

---

### 4.3 Démo 3 — Protobuf (`demo3_protobuf.py`)

**Objectif :** comparer Protobuf et JSON en taille et illustrer la compatibilité arrière.

**Fichiers :**
- `document.proto` — schéma canonique (champs numérotés)
- `document_codec.py` — implémentation stdlib du wire format Protobuf (utilisé si `protoc` n'est pas installé)
- `demo3_protobuf.py` — encode/decode + comparaison de taille

**Workflow :**
1. Créer un `Document` protobuf
2. `SerializeToString()` → bytes compacts
3. `ParseFromString()` → objet Python typé
4. Comparer la taille avec le même contenu en JSON (~2–3× plus petit en Protobuf)
5. Ajouter un champ `priority` (v2) et vérifier que les lecteurs v1 ignorent les champs inconnus

```bash
python3 demo3_protobuf.py
```

**Avec protoc (optionnel) :**
```bash
pip install protobuf
protoc --python_out=. document.proto
python3 demo3_protobuf.py   # utilisera document_pb2.py généré
```

---

## 5. TP guidé — architecture du pipeline

Le dossier `tp_guide/` implémente un **système distribué minimal** qui met en pratique tous les TP (7.1 à 7.4) et le lab sécurité.

### Schéma d'architecture

```
┌─────────────┐     JSON + Bearer      ┌──────────────────┐
│   Client    │ ──────────────────────▶│  API Gateway     │
│ (client.py) │                        │  :8190           │
└─────────────┘                        │  gateway.py      │
                                       │                  │
                                       │  • Auth token    │
                                       │  • Limite taille │
                                       │  • Validation    │
                                       │    JSON (7.1/7.2)│
                                       └────────┬─────────┘
                                                │ HTTP interne
                                                ▼
                                       ┌──────────────────┐
                                       │  Wire Service    │
                                       │  :8121           │
                                       │  services/wire.py│
                                       │                  │
                                       │  • JSON → Proto  │
                                       │  • HMAC sign     │
                                       │  • Stockage      │
                                       └──────────────────┘
```

### Rôle de chaque composant

| Composant | Fichier | Port | Rôle |
|-----------|---------|------|------|
| **Gateway** | `gateway.py` | 8190 | Point d'entrée client. Valide le JSON, vérifie l'authentification, transmet au Wire Service |
| **Wire Service** | `services/wire.py` | 8121 | Encode en Protobuf, signe avec HMAC, stocke le document |
| **Modèles** | `models/` | — | Contrats de données + validation (TP 7.1, 7.2) |
| **Protobuf** | `protobuf/` | — | Schéma et codec binaire (TP 7.3) |
| **Sécurité** | `shared/` | — | HMAC, limites, politique pickle, audit logs |
| **Stockage** | `shared/store.py` | — | Mémoire (documents validés) |

### Token d'authentification

```
Authorization: Bearer secret-token-tp7
```

Requis pour `POST /api/v1/documents`. En production, ce token serait stocké dans une variable d'environnement ou un vault.

---

## 6. TP 7.1 — Contrat JSON et validation stricte

**Fichiers :** `tp_guide/models/document.py`, `tp_guide/models/user.py`  
**Livrable :** `livrables/L1_contrat_json.md`

### Entité `Document`

| Champ | Type | Obligatoire | Règles |
|-------|------|-------------|--------|
| `id` | int | ✅ | Entier > 0 |
| `title` | str | ✅ | 1–200 caractères, non vide après `strip()` |
| `author` | str | ✅ | 1–100 caractères |
| `tags` | list[str] | ❌ | 0–20 éléments, chaque tag 1–50 chars |
| `classification` | str | ❌ | Allowlist : `public`, `internal`, `confidential`, `secret`. Défaut : `internal` |
| `created_at` | str | ❌ | Format ISO 8601 : `YYYY-MM-DDTHH:MM:SSZ` |
| `_internal_score` | float | — | **Jamais sérialisé** (champ interne) |

### Entité `UserPublic`

| Champ | Type | Obligatoire | Règles |
|-------|------|-------------|--------|
| `username` | str | ✅ | 3–30 chars, alphanumérique + underscore |
| `display_name` | str | ✅ | 1–100 chars |
| `role` | str | ✅ | Allowlist : `viewer`, `editor`, `admin` |

### Fonctions exposées

```python
serialize_document(doc) → str       # JSON sans champs sensibles
deserialize_document_v2(raw) → Document
deserialize_user(raw) → UserPublic
```

### Tests automatisés

8 cas de test dans `tests/test_models.py` :
- 2 payloads valides (minimal et complet)
- 3 invalides : champ manquant, type erroné, valeur hors allowlist
- 1 injection de champ inconnu (`priority`)
- 2 tests UserPublic (valide + rôle interdit)

```bash
cd tp_guide
python3 tests/test_models.py
```

---

## 7. TP 7.2 — Versioning JSON

**Fichier :** `tp_guide/models/document.py`  
**Livrable :** `livrables/L2_versioning_matrice.md`

### Évolution du contrat

- **v1 :** `{ "id", "title", "author" }`
- **v2 :** + `tags`, `classification`, `created_at`

### Règles de versioning

| Règle | Détail |
|-------|--------|
| ✅ Ajout de champ optionnel | OK — valeurs par défaut (`tags=[]`, `classification="internal"`) |
| ❌ Retrait de champ | Interdit — casse la rétrocompatibilité |
| ❌ Changement de type | Interdit — casse les lecteurs existants |
| ❌ Champs inconnus | **Refusés** (fail closed) — évite l'injection (`is_admin`, `priority`) |

### Deux lecteurs

| Lecteur | Fonction | Comportement |
|---------|----------|--------------|
| v1 | `deserialize_document_v1()` | Lit uniquement id/title/author. **Ignore** tags et classification s'ils sont présents |
| v2 | `deserialize_document_v2()` | Accepte v1 (défauts) et v2 (validation complète). **Refuse** les champs inconnus |

### Matrice de compatibilité

| Payload | Lecteur | Résultat |
|---------|---------|----------|
| v1 `{"id":1,"title":"X","author":"A"}` | v2 | ✅ Accepté — défauts appliqués |
| v2 avec tags/classification | v1 | ⚠️ Accepté — champs v2 ignorés (perte d'info possible) |
| v2 `classification:"top_secret"` | v2 | ❌ Rejeté — hors allowlist |
| v2 + `"priority":"urgent"` | v2 | ❌ Rejeté — champ inconnu (fail closed) |

### Header API

Le gateway accepte `X-Schema-Version: v1` ou `v2` pour choisir le désérialiseur.

---

## 8. TP 7.3 — Protobuf en Python

**Fichiers :** `tp_guide/protobuf/document.proto`, `document_codec.py`, `services/wire.py`  
**Livrable :** `livrables/L3_protobuf_comparatif.md`

### Schéma `.proto`

```protobuf
message Document {
    int32  id             = 1;
    string title          = 2;
    string author         = 3;
    repeated string tags  = 4;
    string classification = 5;
    string priority       = 6;  // Test compatibilité arrière
}
```

### Pipeline wire

1. Le Gateway valide le JSON côté client
2. Le Wire Service reçoit le JSON validé via `POST /internal/encode`
3. Conversion `Document` (dataclass) → `Document` (protobuf) via `document_to_proto()`
4. `SerializeToString()` produit les bytes compacts
5. HMAC-SHA256 signe les bytes (`shared/hmac_signing.py`)
6. Réponse : `{ wire_b64, signature, wire_size, json_size }`

### Comparaison JSON vs Protobuf (mesures type)

| Critère | JSON | Protobuf |
|---------|------|----------|
| Taille | ~100 octets | ~40 octets |
| Lisibilité | Excellente | Nulle (binaire) |
| Validation | Manuelle (code Python) | Schéma `.proto` |
| Ajout de champ | Gestion manuelle des défauts | Natif (numéros de champs) |
| Tooling | Aucun (stdlib) | `protoc` + runtime |

---

## 9. TP 7.4 — Politique de sérialisation sûre

**Fichier :** `tp_guide/shared/security.py`  
**Livrable :** `livrables/L4_politique_pickle.md`

### Formats interdits sur le réseau

```python
FORBIDDEN_NETWORK_FORMATS = {"pickle", "marshal", "yaml_unsafe", "eval"}
```

La fonction `reject_unsafe_format()` est appelée par le Wire Service avant tout traitement. Si un client tente d'envoyer `format: "pickle"`, la requête est rejetée avec un audit log.

### Tableau de politique (résumé)

| Source | Format autorisé | Contrôles |
|--------|-----------------|-----------|
| API REST (client) | JSON uniquement | Validation stricte, limite taille, auth |
| Inter-services | JSON ou Protobuf | mTLS, HMAC |
| Cache local (même processus) | pickle OK | Données générées localement |
| Fichier uploadé | JSON/CSV/XML defused | Jamais pickle |
| Message queue | JSON ou Protobuf | Schéma registry, signature |
| Stockage persistant | JSON ou Protobuf | HMAC/chiffrement |

### Checklist « Safe Serialization Policy »

Les 10 points sont documentés dans `livrables/L4_politique_pickle.md` et implémentés partiellement dans le code (interdiction pickle, limite taille, validation, HMAC, audit logs, fail closed).

---

## 10. Lab sécurité — Threat modeling

**Fichier :** `lab_securite/lab_securite.md`

### Flux analysé

```
Client (HTTP) → Gateway → Sérialisation → Réseau → Désérialisation
```

À chaque étape, une menace potentielle est identifiée et un contrôle est proposé ou implémenté.

### Menaces et contrôles

| Menace | Point du flux | Contrôle implémenté |
|--------|---------------|---------------------|
| Injection de champs (`is_admin`) | Gateway | Allowlist champs, fail closed |
| Type confusion (`"id": "abc"`) | Validation | `isinstance` strict |
| Payload géant (DoS) | Gateway | `MAX_JSON_PAYLOAD = 1 Mo` |
| Tampering en transit | Wire | HMAC-SHA256 + `compare_digest` |
| Exécution de code (pickle) | Désérialisation | `reject_unsafe_format()` |
| Fuite de données sensibles | Sérialisation | Exclusion `_internal_score`, audit sans payload |
| XXE / bombe XML | Import XML | Rejet DOCTYPE, limite taille (démo 2) |
| Replay | Réseau | 🔲 Non implémenté (nonce/timestamp en prod) |

### Démonstration HMAC (tampering)

Le script `demo.py` inclut un scénario lab :

1. **Encode** un document → Protobuf + signature HMAC valide → décodage **200 OK**
2. **Altère** 1 octet du wire (`tamper=True`) → décodage **403** « Intégrité compromise »

Endpoint dédié : `POST /api/v1/demo/tamper`

### Analyse STRIDE

La matrice STRIDE (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege) est complétée dans `lab_securite/lab_securite.md` pour les composants Gateway et Wire Service.

### Étude d'incident

Scénario documenté : **« Pickle sur endpoint public »** — plan de réponse en 7 étapes (containment, audit, éradication, recovery, prévention, post-mortem).

---

## 11. Livrables documentaires

| Fichier | TP | Contenu |
|---------|-----|---------|
| `livrables/L1_contrat_json.md` | 7.1 | Tableaux de contrat Document + UserPublic, politique d'erreur |
| `livrables/L2_versioning_matrice.md` | 7.2 | Matrice compatibilité v1/v2, justification fail closed sur champs inconnus |
| `livrables/L3_protobuf_comparatif.md` | 7.3 | Tableau JSON vs Protobuf, instructions compilation `protoc` |
| `livrables/L4_politique_pickle.md` | 7.4 | Tableau de politique par source de données, checklist 10 points |

Ces fichiers peuvent être rendus tels quels ou adaptés au contexte de votre projet.

---

## 12. Comment tout lancer

### Live coding (sans serveur)

```bash
cd live_coding
python3 demo1_json_robuste.py
python3 demo2_xml_securise.py
python3 demo3_protobuf.py
```

### TP guidé (avec serveurs)

**Terminal 1 — démarrer les services :**
```bash
cd tp_guide
python3 run.py
```

**Terminal 2 — démo automatisée :**
```bash
cd tp_guide
python3 demo.py          # Parcours TP 7.1 → 7.4 + lab HMAC
python3 client.py        # Test rapide
python3 tests/test_models.py   # 8 tests unitaires
```

### Tests manuels avec curl

```bash
# Santé
curl http://127.0.0.1:8190/health
curl http://127.0.0.1:8121/health

# Créer un document valide
curl -X POST http://127.0.0.1:8190/api/v1/documents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer secret-token-tp7" \
  -d '{"id":1,"title":"Mon rapport","author":"Alice","tags":["tp"],"classification":"internal"}'

# Valider un UserPublic
curl -X POST http://127.0.0.1:8190/api/v1/users/validate \
  -H "Content-Type: application/json" \
  -d '{"username":"alice_d","display_name":"Alice","role":"editor"}'

# Payload invalide → 400
curl -X POST http://127.0.0.1:8190/api/v1/documents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer secret-token-tp7" \
  -d '{"id":1,"title":"X","author":"A","classification":"top_secret"}'

# Sans auth → 401
curl -X POST http://127.0.0.1:8190/api/v1/documents \
  -H "Content-Type: application/json" \
  -d '{"id":1,"title":"X","author":"A"}'
```

### Endpoints disponibles

| Méthode | Chemin | Auth | Description |
|---------|--------|------|-------------|
| GET | `/health` | Non | Santé du gateway |
| POST | `/api/v1/documents` | Oui | Créer un document (validation + pipeline wire) |
| GET | `/api/v1/documents` | Non | Lister les documents |
| GET | `/api/v1/documents/{id}` | Non | Détail d'un document |
| POST | `/api/v1/users/validate` | Non | Valider un UserPublic |
| POST | `/api/v1/demo/tamper` | Non | Démo HMAC (lab sécurité) |

---

## 13. Récapitulatif des fichiers

### Live coding

| Fichier | Description |
|---------|-------------|
| `demo1_json_robuste.py` | Sérialisation JSON avec exclusion champs sensibles et validation fail closed |
| `demo2_xml_securise.py` | Parsing XML défensif (taille, DOCTYPE, allowlist champs) |
| `demo3_protobuf.py` | Encode/decode Protobuf, comparaison taille JSON |
| `document.proto` | Schéma Protobuf de référence |
| `document_codec.py` | Implémentation wire format sans dépendance `protoc` |

### TP guidé — modèles et validation

| Fichier | Description |
|---------|-------------|
| `models/document.py` | Dataclass Document, serialize/deserialize v1 et v2 |
| `models/user.py` | Dataclass UserPublic, validation username/role |
| `shared/validation_helpers.py` | Fonctions communes (allowlist, ISO8601, longueurs) |
| `tests/test_models.py` | 8 tests unitaires TP 7.1 |

### TP guidé — services et sécurité

| Fichier | Description |
|---------|-------------|
| `gateway.py` | API Gateway : auth, validation JSON, routage vers wire |
| `services/wire.py` | Pipeline Protobuf + HMAC, endpoints internes |
| `shared/hmac_signing.py` | `sign_bytes()` / `verify_bytes()` HMAC-SHA256 |
| `shared/security.py` | Limites taille, politique pickle, audit logs |
| `shared/store.py` | Stockage en mémoire des documents validés |
| `shared/http_helpers.py` | Handler HTTP JSON réutilisable |

### Scripts utilitaires

| Fichier | Description |
|---------|-------------|
| `run.py` | Démarre Gateway (:8190) + Wire Service (:8121) |
| `demo.py` | Parcours automatisé de tous les TP et du lab |
| `client.py` | Client HTTP pour tests manuels |

---

## Les 10 points essentiels à retenir

1. **Sérialisation** = objet → bytes ; **désérialisation** = bytes → objet
2. Le **format ≠ le contrat** — JSON sans validation n'est pas sécurisé
3. **JSON** est universel mais la sécurité repose sur le code applicatif
4. **XML** est puissant mais dangereux (XXE, bombes) — parseur sécurisé obligatoire
5. **Protobuf** offre schéma formel, encodage compact et versioning natif
6. **Versioning sûr** = ajouter des champs optionnels, jamais changer types/numéros
7. **`pickle` est interdit** sur entrée non fiable — exécution de code possible
8. **Validation stricte** : présence, type, longueur, allowlist — fail closed
9. **Erreurs sûres** : message générique client, détail dans les logs serveur
10. **HMAC** garantit l'intégrité des données entre services

---

*Module Applications Réparties et Cybersécurité — Séance 7 — Sérialisation et Marshalling (Python)*
