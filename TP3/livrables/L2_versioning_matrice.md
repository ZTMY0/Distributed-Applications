# L2 — Versioning JSON (TP 7.2)

## Évolution v1 → v2

- **v1 :** `id`, `title`, `author`
- **v2 :** + `tags` (list), `classification` (str), `created_at` (str)

## Matrice de compatibilité

| Version payload | Lecteur | Payload exemple | Accepté ? | Raison | Risque |
|-----------------|---------|-----------------|-----------|--------|--------|
| v1 | v2 | `{"id":1,"title":"X","author":"A"}` | ✅ | Champs manquants → défauts (`tags=[]`, `classification=internal`) | Aucun |
| v2 | v1 | `{"id":1,"title":"X","author":"A","tags":[],"classification":"public"}` | ⚠️ | Champs v2 ignorés par lecteur v1 | Perte d'info si v1 réémet |
| v2 altéré | v2 | `{"id":1,"title":"X","author":"A","classification":"top_secret"}` | ❌ | Valeur hors allowlist | Injection de classification |
| v2 + champ inconnu | v2 | `{...,"priority":"urgent"}` | ❌ | **Fail closed** — champs inconnus refusés | Évite injection de métadonnées non prévues |

## Décision : champs inconnus

**Politique retenue : REFUSER** (`REJECT_UNKNOWN_FIELDS = True`)

**Justification sécurité :** Tolérer les champs inconnus ouvre la porte à l'injection de métadonnées (`is_admin`, `priority`, `_internal_score`). En cybersécurité, fail closed > compatibilité permissive.

## Implémentation

- Lecteur v2 : `deserialize_document_v2()` — `tp_guide/models/document.py`
- Lecteur v1 : `deserialize_document_v1()` — lecture tolérante (ignore tags/classification)
- Header API : `X-Schema-Version: v1|v2`
