# Séance 10 — Objets Distants Python : Explication Complète

Ce document décrit l'ensemble du code implémenté pour la séance 10 (Live Coding, TP Guidé et Lab Sécurité) sur l'invocation d'objets distants avec **Pyro5**.

---

## Structure du projet

```
TP4/
├── live_coding/          # Démonstrations guidées en direct
├── tp10/                 # TP guidé (4 exercices)
├── lab_securite/         # Lab sécurité (30 min)
├── requirements.txt      # Dépendance Pyro5
└── EXPLICATION.md        # Ce fichier
```

---

## Prérequis et démarrage

```bash
# Installation (avec pip)
pip install -r requirements.txt

# Alternative sans pip : utiliser le script run.sh (Pyro5 dans vendor/)
./run.sh -m Pyro5.nameserver
./run.sh tp10/server_docs.py
./run.sh tp10/client_docs.py
```

**Ordre impératif** : name server → serveur → client.

---

## Partie 1 — Live Coding

### Démo 1 : CalculatorService

**Fichiers** : `live_coding/server_calculator.py`, `live_coding/client_calculator.py`

Cette démo illustre les briques fondamentales de Pyro5 :

| Composant | Rôle |
|-----------|------|
| `@Pyro5.api.expose` | Liste blanche : seules les méthodes décorées sont accessibles à distance |
| `Daemon` | Serveur réseau qui héberge l'objet distant |
| `locate_ns()` | Connexion au name server pour la découverte de services |
| `register()` | Enregistrement de l'objet sous un nom logique (`example.calculator`) |
| `Proxy(uri)` | Objet local transparent qui délègue les appels au serveur |

La méthode `_internal_reset()` n'est **pas** décorée : elle reste invisible pour les clients distants. C'est le principe d'**exposition minimale**.

### Démo 2 : DocumentService

**Fichiers** : `live_coding/server_documents.py`, `live_coding/client_documents.py`

Extension orientée objet avec :

- Un dictionnaire simulant une base de documents côté serveur
- Validation du type (`isinstance`) et du format (regex alphanumérique + underscore)
- Journalisation de chaque appel entrant via le module `logging`
- Messages d'erreur **génériques** côté client (`"Identifiant invalide"`, `"Document introuvable"`)

### Démo 3 : Erreurs naïves vs défensives

**Fichier** : `live_coding/demo_errors.py`

Compare deux approches :

- **NaiveService** : propage une `FileNotFoundError` brute avec le chemin complet du fichier → **fuite d'information**
- **SecureService** : capture les exceptions, logue les détails en interne (`exc_info=True`), renvoie un message générique au client

> **Principe clé** : deux audiences, deux messages. Le client reçoit un message actionnable sans détail système ; l'équipe technique consulte les logs complets.

---

## Partie 2 — TP Guidé (TP10.1 à TP10.4)

### TP10.1 — Service distant de gestion de documents

**Fichiers** : `tp10/server_docs.py`, `tp10/client_docs.py`, `tp10/architecture.txt`

Le `DocumentService` est publié sous le nom `tp10.documents.service`. Il expose :

- `list_documents(token)` → liste des IDs
- `get_document_content(doc_id, token)` → contenu du document

Le schéma ASCII dans `architecture.txt` décrit le flux : Client → Name Server → Proxy → Daemon → DocumentService.

### TP10.2 — Politique d'exposition

**Fichier** : `tp10/politique_exposition.md`

| Méthode | Exposée ? | Justification |
|---------|-----------|---------------|
| `list_documents` | Oui | Navigation client |
| `get_document_content` | Oui (avec token) | Service principal |
| `_reload_index` | Non | Administration |
| `_get_stats` | Non | Métriques internes |
| `_db_connect` | Non | Accès BDD — jamais |

Le token partagé `secret-tp10-2024` protège les méthodes sensibles via `_check_token()` (méthode interne non exposée).

### TP10.3 — Validation stricte et erreurs sûres

**Fichier** : `tp10/test_validation.py`

Règles implémentées dans `_validate_doc_id()` :

1. **Type** : `doc_id` doit être `str` → sinon `"Paramètre invalide"`
2. **Longueur** : entre 3 et 32 caractères → sinon `"Identifiant invalide"`
3. **Format** : regex `^[a-zA-Z0-9_]+$` → rejette `../../etc`, `doc;DROP`
4. **Valeurs interdites** : pas de `..`, `/`, `;`
5. **Logs serveur** : détaillés avec type et valeur reçue
6. **Message client** : toujours générique

Les tests unitaires couvrent les 8 cas du tableau de la séance (doc valide, inexistant, path traversal, mauvais type, chaîne vide, trop long, None, injection).

### TP10.4 — Surface d'attaque et sérialisation sûre

Contrôles appliqués :

- **Sérialiseur Serpent** (défaut Pyro5) — jamais `pickle` (risque RCE)
- Paramètres et retours : types primitifs uniquement (`str`, `list`)
- **Rate limiting** : 100 appels / 60 secondes pour contrer la surcharge
- Timeout client : `_pyroTimeout = 5` secondes

---

## Partie 3 — Lab Sécurité

### Étude de menaces (5 scénarios)

**Fichiers** : `lab_securite/naive_document_service.py`, `lab_securite/defensive_document_service.py`

| Scénario | Service naïf | Service défensif |
|----------|--------------|------------------|
| Méthode admin exposée (`reset`) | Vulnérable | `reset` non exposé |
| Client non authentifié | Accès libre | Token obligatoire |
| Argument malformé (dict) | Comportement imprévisible | Rejet avec `TypeError` |
| Exception bavarde | `KeyError` brute | Message générique |
| Surcharge serveur | Aucune protection | Rate limiting 50/min |

### Exercice de durcissement

Le service naïf contient volontairement :

```python
self.secret_key = "sk-1234567890abcdef"  # secret dans l'instance exposée

@Pyro5.api.expose
def reset(self):
    print(f"Reset — clé secrète: {self.secret_key}")  # fuite dans les logs
```

Le service défensif corrige chaque point :

- Secret déplacé dans `_SecureConfig` (classe interne, hors instance exposée)
- Seules `get()` et `list_documents()` sont exposées
- Validation, authentification, rate limiting, gestion d'exceptions

### Tests et démonstration

```bash
# Terminal 2 — serveur naïf
python lab_securite/naive_document_service.py

# Terminal 3 — serveur défensif (autre daemon ou remplacer)
python lab_securite/defensive_document_service.py

# Terminal 4 — démonstration des scénarios
python lab_securite/client_security_lab.py

# Tests unitaires (sans name server pour test_validation et test_exposure)
cd tp10 && python test_validation.py
cd lab_securite && python test_exposure.py
```

**Fichier** : `lab_securite/checklist_securite.md` — checklist annotée Remote Object Security Baseline.

---

## Concepts clés à retenir

1. **Objet distant ≠ fonction RPC** : on expose une instance entière avec état et plusieurs méthodes
2. **Proxy** : objet local fantôme qui intercepte les appels et les achemine via le réseau
3. **Name server** : découplage par nom logique — le client ne connaît jamais l'adresse physique
4. **`@expose` = liste blanche** : sans décorateur, la méthode est invisible à distance
5. **Valider côté serveur** : type, longueur, format de chaque paramètre entrant
6. **Deux messages d'erreur** : générique pour le client, détaillé dans les logs internes
7. **Serpent, pas pickle** : la désérialisation est un vecteur d'attaque (RCE)
8. **Exposition minimale** : auditer régulièrement les méthodes décorées et le name server

---

## Livrables réalisés

| Livrable | Fichier |
|----------|---------|
| Service orienté objet distant | `tp10/server_docs.py` |
| Client consommateur | `tp10/client_docs.py` |
| Tableau politique d'exposition | `tp10/politique_exposition.md` |
| Code de validation + tests | `tp10/test_validation.py` |
| Checklist sécurité annotée | `lab_securite/checklist_securite.md` |
| Schéma d'architecture | `tp10/architecture.txt` |
| Live coding complet | `live_coding/` |
| Lab durcissement naïf → défensif | `lab_securite/` |

---

## Commandes de test rapide (TP10)

```bash
# Terminal 1
python -m Pyro5.nameserver

# Terminal 2
python tp10/server_docs.py

# Terminal 3
python tp10/client_docs.py
```

Sortie attendue du client : liste des documents, contenu de `doc_001`, puis gestion propre des cas d'erreur (doc inexistant, path traversal, mauvais type, token invalide, etc.).
