# L1 — Contrat JSON + Validation (TP 7.1)

## Document

| Champ | Type | Obligatoire | Règles | Exemple |
|-------|------|-------------|--------|---------|
| `id` | int | ✅ | Entier > 0 | `42` |
| `title` | str | ✅ | 1–200 chars, non vide après strip | `"Rapport Q1"` |
| `author` | str | ✅ | 1–100 chars | `"Alice Dupont"` |
| `tags` | list[str] | ❌ | 0–20 éléments, chaque tag 1–50 chars | `["finance"]` |
| `classification` | str | ❌ | Allowlist, défaut `internal` | `"confidential"` |
| `created_at` | str | ❌ | ISO 8601 `YYYY-MM-DDTHH:MM:SSZ` | `"2026-01-15T10:30:00Z"` |

**Allowlist classification :** `public`, `internal`, `confidential`, `secret`

**Champs exclus de la sérialisation :** `_internal_score`

## UserPublic

| Champ | Type | Obligatoire | Règles | Exemple |
|-------|------|-------------|--------|---------|
| `username` | str | ✅ | 3–30 chars, `[a-zA-Z0-9_]` | `"alice_d"` |
| `display_name` | str | ✅ | 1–100 chars | `"Alice Dupont"` |
| `role` | str | ✅ | Allowlist : viewer, editor, admin | `"editor"` |

## Implémentation

- Code : `tp_guide/models/document.py`, `tp_guide/models/user.py`
- Tests : `tp_guide/tests/test_models.py`

## Politique d'erreur

- Client : message générique `"Payload invalide"`
- Serveur : détail dans `logging.warning`
