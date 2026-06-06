# Politique d'exposition — DocumentService (TP10.2)

| Méthode                  | Exposée ? | Pourquoi                              | Risque si exposée sans contrôle        |
|--------------------------|-----------|---------------------------------------|----------------------------------------|
| `list_documents()`       | Oui       | Navigation client                     | Fuite de noms de fichiers internes     |
| `get_document_content()` | Oui       | Service principal (avec token)      | Path traversal, accès non autorisé     |
| `_reload_index()`        | Non       | Opération d'administration            | Déni de service, corruption d'état     |
| `_get_stats()`           | Non       | Métriques internes                    | Fuite d'informations opérationnelles   |
| `_db_connect()`          | Non       | Accès base de données                 | Compromission totale du stockage       |
| `_check_token()`         | Non       | Contrôle d'authentification interne | Contournement de l'authentification    |

## Note sécurité (TP10.2)

Seules les méthodes marquées `@Pyro5.api.expose` sont accessibles à distance.
Les méthodes internes (`_reload_index`, `_get_stats`, `_db_connect`, `_check_token`)
ne portent pas ce décorateur et restent invisibles pour les clients distants.
Les méthodes sensibles exigent un token partagé (`secret-tp10-2024`) — en production,
un mécanisme d'authentification robuste (JWT, mTLS) remplacerait ce token statique.
