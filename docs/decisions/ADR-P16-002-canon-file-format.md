# ADR-P16-002: Canon registry file format and seeding rules

Status: proposed (default taken, owner may change).

## Context
- Pack A2 names `backend/api/knowledge/canon/kb_canon.yaml` and an idempotent command `seed_knowledge_canon` that never overwrites admin edits.
- `backend/pyproject.toml` does not list a YAML library. It may be installed through another package; this was not verified. Pack rule 8 needs a `DEPENDENCIES.md` entry before a new dependency.
- The existing seed (`0002_seed_knowledge_library.py`) uses `get_or_create` on title, so title is the only key it knows. `isbn_doi` and `url` exist on `KnowledgeSource` but are often blank.
- `allowed_use` and `visibility` exist only on the unmerged branch `eusam/feat-p15-task2`.

## Options
| Option | For | Against |
|---|---|---|
| A. YAML as in the pack | Matches the pack, readable | Needs an approved dependency or an unverified transitive one |
| B. JSON file, same keys | Standard library, no dependency | Less pleasant to edit by hand, no comments |
| C. Python module of dicts | No parser | Code change for every source edit |

## Decision
B for slice 1: `kb_canon.json`. Keys follow the pack list (title, title_ar, publisher, source_type, authority_tier, credibility, recency_decay_domain, domains, license, license_url, allowed_use, visibility, refresh_policy, key_topics, language, locale). Upsert key order: `isbn_doi`, then `url`, then title. The command fills empty fields only, never deletes, has `--dry-run`, and prints a count of created, filled and skipped. Every row is `metadata_only` and unreviewed regardless of the licence guess in the file. Fields that do not exist on the model yet (`allowed_use`, `visibility`, `refresh_policy`) are written only when the model has them. A later change to YAML is a format swap with the same keys.

## Consequences
- No new dependency. Safe to run twice. Nothing is ingested.
- Pack file name differs (`.json`, not `.yaml`); the pack text must be updated when the owner chooses.
- Undo: rows are additive; set `is_active` false in admin. No delete command exists.
- Risk: a wrong title match can create a duplicate row of an existing seed source. The dry run shows it first.
