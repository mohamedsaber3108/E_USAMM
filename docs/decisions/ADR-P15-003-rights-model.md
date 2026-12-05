# ADR-P15-003: Rights model for knowledge sources

Status: proposed (default taken, owner may change). Legal text is not written here.

## Context
- Rules: KB2 and KB4 in `02_FINAL_DECISIONS.md`; P15 K3; file 07 (never ingest `metadata_only`; no source text in learner content).
- Today `KnowledgeSource` has a free-text `license` (migration 0006) and no machine rule. The seed migration adds about 42 sources. The course generator picks sources by `is_active` only.
- AWS public docs: CC BY-SA 4.0 for text, MIT-0 for code, per the pack (cited from AWS Site Terms; not re-checked here). AWS Training and Skill Builder: personal use only, no copying or derivative works.

## Options
| Option | For | Against |
|---|---|---|
| A. Keep free-text `license` only | No change | Code cannot enforce it |
| B. One `allowed_use` enum plus `visibility` enum, human review stamp | Simple to enforce in one helper; matches the pack | Coarse; a source with mixed terms needs a split |
| C. Per-document and per-chunk rights | Precise | Heavy for slice 1 |

## Decision
B, with room for C later (documents may carry their own `allowed_use` that can only be equal or stricter than the source).

Fields on `KnowledgeSource` (all additive):
- `allowed_use`: `metadata_only` (default) | `grounding_only` | `quote_with_attribution` | `redistributable`.
- `visibility`: `internal` (default) | `citable` | `public`.
- `license_url`, `rights_note`, `vendor`, `doc_version`.
- `rights_reviewed_by`, `rights_reviewed_at`.

Rules, enforced in one helper `ingestion_allowed(source)` and reused by every caller:
1. `metadata_only`: never ingested, never retrieved as text. Metadata may be cited.
2. `grounding_only` and above: ingestable only when `rights_reviewed_at` is set by an admin. Seeded sources start unreviewed.
3. Retrieval returns only chunks whose source passes the helper at query time (so lowering a source's level hides its chunks at once).
4. `grounding_only`: text may inform original writing. The overlap guard rejects generated text with more than N consecutive copied words (default 12). `quote_with_attribution`: short quotes allowed with a `ContentCitation` row. `redistributable`: still passes the overlap guard by default.
5. Learners see only sources with `visibility` of `citable` or `public`, as references with links. Never the chunk text.
6. A change to `allowed_use`, `visibility` or review fields needs an admin permission and writes `core.AdminAuditLog`.
7. AWS Training content and any paid book or course without a written licence: `metadata_only`.
8. Raising a level on retired or changed terms is never automatic. A changed `content_hash` or `doc_version` on a source clears `rights_reviewed_at` for review again.

## Consequences
- Safe by default: nothing is ingested until an owner or admin reviews rights.
- The existing `license` text stays as the human label; the enum is the rule.
- Legal questions (ShareAlike on derived text) stay with the owner; the default is original writing plus attribution.
- Undo: new fields are additive; setting everything to `metadata_only` stops all ingestion and retrieval of text.
- Risk: admins can set a wrong level. Audit rows and the review stamp make that traceable.
