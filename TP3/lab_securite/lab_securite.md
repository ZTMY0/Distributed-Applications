# Lab Sécurité — Threat Modeling Sérialisation

**Système :** Pipeline Sérialisation Distribué (Séance 7)  
**Durée :** 30 min

---

## 1. Le flux analysé

```
Client (HTTP) → API Gateway → Sérialisation (encode) → Réseau (TCP) → Désérialisation (decode+valid.)
     │               │                  │                    │                    │
  Payload        Auth bypass         Fuite champs         MITM /              Exécution code
  malformé       Injection           sensibles            Tampering           (pickle)
                                    dans JSON            Replay              Payload géant
```

Implémentation : `tp_guide/gateway.py` (validation JSON) → `tp_guide/services/wire.py` (Protobuf + HMAC).

---

## 2. Identification des menaces

| Menace | Description | Point du flux | Contrôle implémenté |
|--------|-------------|---------------|---------------------|
| **Tampering** | Modification du payload en transit | Réseau (wire) | HMAC-SHA256 (`shared/hmac_signing.py`), `compare_digest` |
| **Injection de champs** | Ajout `is_admin: true` dans JSON | Client → Gateway | Allowlist champs (`reject_unknown_fields`), fail closed |
| **Replay** | Renvoi d'un payload capturé | Réseau | ⚠️ Non implémenté (nonce/timestamp à ajouter en prod) |
| **Fuite logs** | Token ou `_internal_score` dans logs | Sérialisation | Exclusion champs sensibles, audit sans payload |
| **Payload géant (DoS)** | JSON/XML > 1 Mo | Client → API | `MAX_JSON_PAYLOAD`, rejet avant parsing |
| **Exécution de code** | `pickle.loads()` sur entrée réseau | Désérialisation | `reject_unsafe_format("pickle")` — formats inertes uniquement |
| **Type confusion** | `"id": "abc"` au lieu d'int | Désérialisation | `isinstance` strict, pas de coercition |
| **XXE / bombe XML** | DOCTYPE, entités imbriquées | Import XML legacy | Rejet DOCTYPE, limite taille (`demo2_xml_securise.py`) |
| **Classification injection** | `"classification": "top_secret"` | Validation | Allowlist `public/internal/confidential/secret` |

---

## 3. Démonstration HMAC (intégrité)

```bash
cd tp_guide
python run.py          # Terminal 1
python demo.py         # Terminal 2 — scénario tampering
```

Le scénario `demo_tp74_lab` :
1. Encode un document → Protobuf + signature HMAC
2. Vérifie le décodage avec signature valide → **200 OK**
3. Altère 1 octet du wire (`tamper=True`) → **403 tampered**

Code clé :

```python
# shared/hmac_signing.py
def verify_bytes(payload: bytes, received_sig: str) -> bool:
    expected = hmac.new(SECRET_KEY, payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, received_sig)
```

---

## 4. Checklist « Secure Deserialization Baseline » — État du système

| # | Critère | Statut | Commentaire |
|---|---------|--------|-------------|
| 1 | Formats inertes uniquement (JSON/Protobuf) sur entrée réseau | ✅ | Pickle interdit via `FORBIDDEN_NETWORK_FORMATS` |
| 2 | Interdiction pickle/yaml.load/eval sur entrées réseau | ✅ | TP 7.4 — `reject_unsafe_format` |
| 3 | Limite taille payload avant parsing | ✅ | 1 Mo JSON, 512 Ko wire |
| 4 | Validation structure (dict, champs allowlist) | ✅ | `models/document.py`, `models/user.py` |
| 5 | Validation types stricts (isinstance) | ✅ | Pas de coercition implicite |
| 6 | Validation valeurs (bornes, allowlist enums) | ✅ | classification, role, username regex |
| 7 | Signature HMAC inter-services | ✅ | Wire pipeline Protobuf |
| 8 | Auth avant traitement sensible | ✅ | Bearer token sur POST documents |
| 9 | Logs sans données sensibles | ✅ | Audit masque payload/token |
| 10 | Fail closed par défaut | ✅ | Toute anomalie → `Payload invalide` |
| 11 | Message générique client / détail logs | ✅ | Pattern logging.warning + ValueError générique |
| 12 | Timeout parsing (DoS) | 🔲 À implémenter | Ajouter timeout sur gros XML |
| 13 | Nonce anti-replay | 🔲 À implémenter | Timestamp + fenêtre glissante |
| 14 | mTLS inter-services | 🔲 Prod | Zero trust — réseau interne ≠ confiance |
| 15 | Fuzzing payloads malformés | 🔲 Recommandé | `tests/test_models.py` comme base |

---

## 5. Matrice STRIDE — Composant : Gateway + Wire Service

| Catégorie | Menace | Contrôle |
|-----------|--------|----------|
| **S** — Spoofing | Client usurpe un service interne | Bearer token, HMAC clé partagée (env `SERIALIZATION_HMAC_KEY`) |
| **T** — Tampering | Altération bytes Protobuf en transit | HMAC vérifié avant `ParseFromString` |
| **R** — Repudiation | Création document niée | Audit log append-only (`.audit.log`) |
| **I** — Information Disclosure | `_internal_score` fuité dans JSON API | Exclusion à la sérialisation (`EXCLUDED_FIELDS`) |
| **D** — Denial of Service | Payload 100 Mo | `check_payload_size` avant `json.loads` |
| **E** — Elevation of Privilege | Injection `role: admin` via JSON | Allowlist rôles, champs inconnus refusés |

---

## 6. Étude d'incident : « Pickle sur endpoint public »

**Scénario :** Un développeur a ajouté `pickle.loads(request.body)` sur un endpoint d'upload pour « gagner du temps ». L'endpoint est exposé sur Internet depuis 2 heures.

### Plan de réponse

| # | Étape | Action | Priorité |
|---|-------|--------|----------|
| 1 | **Containment** | Désactiver l'endpoint immédiatement (feature flag / rollback) | 🔴 URGENT |
| 2 | **Audit** | Analyser logs 2h : IPs sources, payloads, commandes exécutées | Immédiat |
| 3 | **Éradication** | Remplacer pickle par JSON + validation stricte | Dans l'heure |
| 4 | **Évaluation** | Vérifier compromission serveur (webshell, cron, exfiltration) | Selon audit |
| 5 | **Recovery** | Redéployer instance propre, rotation secrets/HMAC | Après éradication |
| 6 | **Prévention** | Linter interdisant `pickle.loads` en CI, revue code obligatoire | Semaine |
| 7 | **Post-mortem** | Rapport blameless + mise à jour politique TP 7.4 | 48h |

### Points clés

- `pickle.loads()` sur entrée non fiable = **RCE immédiate** (équivalent `eval`).
- Le containment précède l'investigation : chaque minute expose le serveur.
- Alternative : JSON + `deserialize_document_v2()` + HMAC (voir `tp_guide/`).

---

## 7. Synthèse

> Pour chaque point du flux où des données sont transformées, demandez : **« Qui contrôle ces bytes ? Et que peut-il me faire faire ? »**
