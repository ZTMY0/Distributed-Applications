# Checklist — Remote Object Security Baseline (Lab Sécurité)

## Service naïf — failles identifiées

| # | Scénario | Présent ? | Description |
|---|----------|-----------|-------------|
| 1 | Méthode exposée par erreur | Oui | `reset()` décorée `@expose` |
| 2 | Client non authentifié | Oui | Aucun token requis |
| 3 | Argument malformé | Oui | Pas de validation de type |
| 4 | Exception bavarde | Oui | `KeyError` brute propagée |
| 5 | Surcharge du serveur | Oui | Aucun rate limiting |
| 6 | Secret dans attribut public | Oui | `self.secret_key` exposé |
| 7 | Fuite dans les logs | Oui | `print()` avec clé secrète |

## Service défensif — corrections

| # | Contrôle | Implémenté |
|---|----------|------------|
| 1 | Exposition minimale | Oui |
| 2 | Pas de secrets dans l'instance | Oui |
| 3 | Validation type et format | Oui |
| 4 | Gestion d'exceptions | Oui |
| 5 | Journalisation contrôlée | Oui |
| 6 | Authentification minimale | Oui |
| 7 | Timeouts côté client | Oui |
| 8 | Sérialiseur sûr (Serpent) | Oui |
| 9 | Rate limiting | Oui |
