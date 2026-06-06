# Séance 6 — Communication, APIs et Fiabilité

Travaux pratiques pour le module **Applications Réparties et Cybersécurité**.

## Structure

```
TP2/
├── seance 6.html          # Cours complet (référence)
├── live_coding/           # Live coding (3 mini-exemples)
├── tp_guide/              # TP guidé — implémentation Python complète ⭐
│   ├── run.py             # Démarre gateway + 3 micro-services
│   ├── demo.py            # Démo TP 6.1/6.2/6.3 + scénarios S1/S2/S3
│   ├── client.py          # Client avec politiques de fiabilité
│   ├── gateway.py         # API Gateway (auth, rate limit, routing)
│   ├── services/          # auth, documents, search
│   └── shared/            # store, security, reliability
├── livrables/             # Documentation complémentaire (référence)
└── lab_securite/          # STRIDE + incident response
```

## Live coding — Lancer les exemples

**Terminal 1 — Serveur :**

```bash
cd live_coding
python server.py
```

**Terminal 2 — Client :**

```bash
cd live_coding
python client.py
```

**Terminal 2 — Retry (serveur doit tourner) :**

```bash
cd live_coding
python retry.py
```

### Tests manuels rapides

```bash
# Health check
curl http://127.0.0.1:8080/health

# Créer un document (avec auth)
curl -X POST http://127.0.0.1:8080/documents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer secret-token-abc123" \
  -d '{"title": "Test", "content": "Hello"}'

# Sans auth → 401
curl -X POST http://127.0.0.1:8080/documents \
  -H "Content-Type: application/json" \
  -d '{"title": "X", "content": "Y"}'
```

## TP Guidé (implémentation Python)

```bash
cd tp_guide
python run.py      # Terminal 1
python demo.py     # Terminal 2
```

Voir `tp_guide/README.md` pour l'architecture et les endpoints.

Documentation de référence : `livrables/L1_contrat_api.md`, `L2_…`, `L3_…`

## Lab sécurité

Voir `lab_securite/lab_securite.md` : analyse STRIDE, checklist baseline, réponse à l'incident « token leaked ».
