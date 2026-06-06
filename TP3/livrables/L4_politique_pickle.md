# L4 — Politique de sérialisation sûre (TP 7.4)

## Tableau « Politique de sérialisation »

| Source des données | Format autorisé | Contrôles requis | Justification |
|--------------------|-----------------|------------------|---------------|
| API REST (entrée client) | JSON uniquement | Validation stricte, limite taille, auth | Entrée non fiable → format inerte |
| Inter-services (réseau interne) | JSON ou Protobuf | mTLS, validation, HMAC | Zero trust — réseau interne ≠ confiance |
| Cache local (même processus) | pickle autorisé | Données générées localement uniquement | Confiance totale, pas d'entrée externe |
| Fichier uploadé par utilisateur | JSON/CSV/XML (defused) | Limite taille, validation, sandbox | Jamais pickle : risque RCE |
| File de messages (Kafka, RabbitMQ) | JSON ou Protobuf | Schéma registry, validation, signature | Producteurs multiples → interop sûre |
| Stockage persistant (DB, fichier) | JSON ou Protobuf | Intégrité HMAC/chiffrement, migration schéma | Données altérables entre écriture/lecture |

## Checklist « Safe Serialization Policy »

1. **Interdire** `pickle` / `marshal` / `shelve` pour toute entrée non fiable
2. **Utiliser** `yaml.safe_load()` au lieu de `yaml.load()`
3. **Limiter** la taille des payloads avant parsing (1 Mo max)
4. **Valider** chaque champ après désérialisation (type, longueur, allowlist)
5. **Signer** les données sérialisées en transit (HMAC-SHA256)
6. **Logger** les échecs sans données sensibles
7. **Versionner** les contrats (champs optionnels, pas de breaking change)
8. **Tester** cas limites : vide, géant, types incohérents, champs inconnus
9. **Reviewer** tout usage de pickle en code review (grep CI)
10. **Documenter** le format accepté à chaque point d'entrée

## Implémentation TP

- `tp_guide/shared/security.py` — `FORBIDDEN_NETWORK_FORMATS`, `reject_unsafe_format()`
- Démonstration : `python tp_guide/demo.py` (scénario 4)
