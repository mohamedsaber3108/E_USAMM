# P15 Slice 1 Plan: Internal Knowledge Base (RAG), rights, blueprints

Base: main a811d9a. Branch: eusam/docs-p15-plan. Docs only: no code, tests or migrations changed.

Method: read `docs/kiro-pack/` files 01, 02 (KB1 to KB4), 07 (P15 addendum), 04 (KB section), 03 (tools list) and P15. Then read real code: `backend/api/knowledge/{models,views,urls}.py`, `backend/services/{knowledge_service,source_authority_service (top),ai_service (embedding part),enhanced_course_generator (source part)}.py`, `backend/api/admin_ai/flags.py`, `backend/config/settings/base.py` (database part), `backend/pyproject.toml`, `docker-compose.yml`, `.github/workflows/ci.yml`, `frontend/src/App.tsx` and the places that name `/knowledge`. Not read: `AdminKnowledge.tsx` and `KnowledgeLibrary.tsx` bodies (518 and 663 lines), the seed migration body. Nothing was run: no tests, no database, no browser. Status docs were not trusted.

## 1. PART A classification

| Task | Status | Evidence |
|---|---|---|
| A1 `KnowledgeSource` rights fields (`allowed_use`, `license_url`, `rights_note`, `visibility`, `vendor`, `doc_version`, ...) | MISSING | `backend/api/knowledge/models.py`: only a free-text `license` (migration 0006), `authority_tier`, `recency_decay_domain`. No `allowed_use`. |
| A1 ingestion/refresh fields (`ingestion_status`, `content_hash`, `last_fetched_at`, `refresh_policy`) | MISSING | same file |
| A1 `SourceDocument` | MISSING | no such class in `knowledge/models.py` |
| A1 `SourceChunk` (text, tokens, heading path, embedding, concepts, scores) | MISSING | no such class. Nothing in `backend/` stores a vector (grep for pgvector and VectorField: no code use) |
| A1 `CertificationBlueprint`, `BlueprintMapping` | MISSING | no such class |
| A1 `KnowledgeUpdateAlert` | MISSING | no such class |
| A1 `ContentCitation`, `GenerationAudit`, `PromptVersion`, `QualityStandard`, `Concept`, `ConceptRelationship`, `CourseConceptMap`, `SourceScoreModifier` | REAL | `knowledge/models.py`. `ContentCitation` and `GenerationAudit` are reused as is. `GenerationAudit.metadata` JSON can hold retrieved chunk ids with no migration. |
| A1 authority score | REAL | `services/source_authority_service.py`: `compute_authority_score`, `persist_modifiers`, `compute_evidence_weighted_score`. P16 may extend it; P15 must reuse it. |
| A2 pipeline: fetch, extract, chunk, embed, tag, report | MISSING | no ingestion code in `services/` or `tasks/`. `django_rq` is installed (`config/settings/base.py:68`, `pyproject.toml`), so jobs are possible. |
| A2 libraries for PDF/HTML extraction (pypdf, trafilatura) | MISSING | not in `pyproject.toml`. The pack catalogue lists them as "verify licenses" (`03_REPOS_CATALOG.md`). Rule 8 needs a `docs/decisions/DEPENDENCIES.md` entry first, and that file is not on main. |
| A2 pgvector extension and Python package | MISSING | no migration, no package, CI and compose both use `postgres:15` images without pgvector (`.github/workflows/ci.yml:15,84`, `docker-compose.yml:5`) |
| A2 Bedrock embedding model config | PARTIAL | `services/ai_service.py:160` `EMBEDDING_MODELS` has `amazon.titan-embed-text-v2:0` and `cohere.embed-english-v3`. Nothing calls them: `BedrockClient.invoke_model` is the text-generation call, and `EMBEDDING_MODELS` is referenced nowhere else. No `embed()` method. |
| A3 `knowledge_service.retrieve()` hybrid search | MISSING | `services/knowledge_service.py` has `get_sources_for_topic` (match on `key_topics`, title, description) and `build_source_context` (title, authors, type only) |
| A3 generator grounding with chunk text | PARTIAL | `enhanced_course_generator.py` (~l.93-110, 256) injects the source list into the prompt. It reads `KnowledgeSource` by `is_active` only, with no rights filter, and passes no content. |
| A3 citations written after generation | PARTIAL | `KnowledgeService.create_citation` exists. Whether the generator calls it for every card was not checked. |
| A3 overlap guard (copied n-grams) | MISSING | no code. `quality_assurance_service.py` was not read for it (listed by grep as a caller of the knowledge service only). |
| A3 `GenerationAudit` stores chunk ids | PARTIAL | field `metadata` exists; `log_generation(metadata=...)` accepts a dict. Nothing writes chunk ids because no chunks exist. |
| A3 freshness loop | MISSING | no alert model |
| A4 Admin KB Manager | PARTIAL | `frontend/src/pages/AdminKnowledge.tsx` (518 lines) at `/admin/knowledge` (`App.tsx:203`, `adminConfig.ts:26`). Body not read. No rights queue, no chunk preview, no test-retrieval, no blueprint manager in the model layer, so those cannot exist. |
| A5 Blueprints and coverage report | MISSING | no model, no view, no page |
| A6 `/knowledge` hidden behind `kb.public_library` default OFF | MISSING | `App.tsx:185` route is public. Links: `Footer.tsx:37`, `featureCatalog.ts:151-159`, `GlobalSearch.tsx:35,47`. Flag registry has `knowledge_library` with default True (`api/admin_ai/flags.py:25`) and "Not enforced yet" (file header, `enforced: False`). No `kb.public_library`. |
| A6 per-lesson "References" | PARTIAL | `CourseDetail.tsx:63` calls `/knowledge/citations/for-content/` (public). Whether the player shows References was not checked. |
| A6 redirect for old library links | MISSING | no redirect code |
| A7 tests | MISSING | no tests for rights, retrieval, overlap, blueprints. `backend/api/knowledge/` has no `tests*.py` file. |

## 2. Conflicts found

1. **Public API leaks the library.** `KnowledgeSourceViewSet` list and retrieve are `AllowAny` (`knowledge/views.py`, `get_permissions`). Hiding the React route is not enough. The API must obey the flag too (slice 1, task 3).
2. **Flag key clash.** `MODULES` already has `knowledge_library` default True, and is not enforced anywhere. P15 and file 07 name `kb.public_library` default OFF. Plan: add a new key `kb.public_library` default False in `flags.py` and keep `knowledge_library` unchanged (no deletion). P06 owns the flag registry, so this is one added row, not a redesign. Owner of flags should confirm.
3. **Seeded sources have no rights.** Migration `0002_seed_knowledge_library.py` seeds about 42 `title` entries. They get `allowed_use = metadata_only` by default when the field is added (rule KB4). Nothing may be ingested until a human sets a higher value.
4. **Embedding model language.** `cohere.embed-english-v3` is English only; USAM needs Arabic. Titan Text Embeddings V2 is the multilingual one (per AWS docs; verify in the account). Do not use the Cohere entry for Arabic.
5. **Postgres and tests.** `base.py:348` falls back to SQLite when `POSTGRES_DB` is unset. A pgvector column cannot exist on SQLite. CI uses `postgres:15` without the extension. So a vector column cannot go in slice 1 without changing CI. See ADR-P15-001.
6. **Dependencies.** `backend/requirements.txt` contains only `openpyxl`; real deps are in `backend/pyproject.toml`. Docs that say "requirements" mean that file.
7. **Course generator ignores rights.** `enhanced_course_generator.py` and `get_sources_for_topic` choose sources by `is_active`. They must filter by `allowed_use` before any chunk text enters a prompt.
8. **Existing `license` text field.** Keep it. `allowed_use` is the machine rule; `license` stays as the human label.

## 3. Ordered tasks (small, additive, one PR each)

| # | Task | Files | Migration | Tests |
|---|---|---|---|---|
| 1 | Rights fields on `KnowledgeSource`: `allowed_use` (default `metadata_only`), `visibility` (default `internal`), `license_url`, `rights_note`, `vendor`, `doc_version`, `rights_reviewed_by`, `rights_reviewed_at`. Add `ingestion_allowed(source)` helper. | `backend/api/knowledge/models.py`, `backend/services/knowledge_rights.py` (new), `admin.py` | Yes, additive, defaults only, no data rewrite | Default is `metadata_only`; helper false for `metadata_only` and for unreviewed `grounding_only`; true only after review |
| 2 | Rights in serializers and admin write path. Only a user with an admin permission can raise `allowed_use`. Each change writes an audit row (`core.AdminAuditLog`). | `knowledge/serializers.py`, `knowledge/views.py` | No | Non-admin cannot change; audit row written |
| 3 | Flag `kb.public_library` (default False). Backend: `KnowledgeSourceViewSet` list and retrieve return 404 when OFF and the caller is not staff. Frontend: `/knowledge` route, footer link and global-search type hide when OFF. Old URL shows an explain page, not a broken page. `for-content` citations stay public but return only `visibility in (citable, public)` sources. | `api/admin_ai/flags.py`, `knowledge/views.py`, `App.tsx`, `Footer.tsx`, `GlobalSearch.tsx`, `featureCatalog.ts`, `en.json`, `ar.json` | No | Flag OFF: anonymous 404, staff 200; ON: 200; citations hide `internal` sources |
| 4 | `SourceDocument` and `SourceChunk` models without a vector column. Chunk has `text`, `tokens`, `heading_path`, `order`, `checksum`, `authority_score`, `freshness_score`. | `knowledge/models.py` | Yes, new tables only | Create and read; unique (`document`, `order`) |
| 5 | Chunker: heading-aware, 300 to 800 tokens, 10 to 15 percent overlap, pure Python, no new dependency. Token count by a simple word-based estimate, labelled as an estimate. | `backend/services/kb_chunker.py` (new) | No | Sizes, overlap, headings kept, empty input |
| 6 | Ingestion job for admin-pasted text or markdown file only (no URL fetch yet). Refuses `metadata_only` and unreviewed sources. Idempotent by `content_hash`. Runs as a `django_rq` job and writes a report row. | `backend/tasks/kb_ingest.py` (new), `knowledge/views.py` (one admin action) | No | `metadata_only` rejected; same text twice gives no duplicates; report counts |
| 7 | Keyword retrieval `retrieve()` over chunks: Postgres full-text where available, `icontains` fallback on SQLite. Filters: vendor, `allowed_use`, min authority, max age. Score = text rank x authority x freshness using `source_authority_service`. | `services/knowledge_service.py` | No | Golden queries on fixture chunks; rights filter; works on SQLite and Postgres |
| 8 | Grounded generation: `enhanced_course_generator` uses `retrieve()` when chunks exist, else today's behaviour. Writes chunk ids to `GenerationAudit.metadata` and `ContentCitation` rows. Add the overlap guard (reject more than N consecutive copied words, N set by decision, default 12). | `services/enhanced_course_generator.py`, `services/kb_overlap.py` (new) | No | Overlap guard blocks a copied passage; citations created; no chunks means old path |
| 9 | Embeddings. Only after the Postgres check in section 4 says the extension exists. `embed()` through `BedrockClient` with Titan V2. Nullable vector column in its own migration. Hybrid ranking. | `ai_service.py`, `knowledge/models.py`, migration | Yes, separate, may be vendor-guarded | Mocked Bedrock; migration up and down; skip on SQLite |
| 10 | `CertificationBlueprint`, `BlueprintMapping`, coverage calculation, admin list. One public exam guide imported by hand. | `knowledge/models.py`, `services/kb_blueprint.py` (new) | Yes, new tables | Coverage percent; gaps listed |
| 11 | `KnowledgeUpdateAlert` and the admin KB manager additions (rights queue, chunk preview, test retrieval). | `knowledge/models.py`, `AdminKnowledge.tsx` | Yes, new table | Alert on changed `content_hash` |

Slice 1 = tasks 1 to 3 and 4 to 7 as separate PRs in this order. Tasks 8 to 11 are slice 2 and later. Task 9 is gated by the Postgres check, not by calendar.

New dependencies in slice 1: none. PDF, EPUB and URL fetching wait for a `DEPENDENCIES.md` entry (name, version, licence, alternatives) and the robots and terms rules in P15 K3.

## 4. Postgres extensions on the server: UNKNOWN

Nothing in the repo says what the production database offers. Check read-only, as the database admin, from `psql`:

- `SHOW server_version;`
- `SELECT name, default_version, installed_version FROM pg_available_extensions WHERE name = 'vector';`
- `SELECT extname, extversion FROM pg_extension;`
- `SELECT rolcreatedb, rolsuper FROM pg_roles WHERE rolname = current_user;` (the app role needs rights to run `CREATE EXTENSION`, or a DBA must run it once)

Read: no row for `vector` in `pg_available_extensions` means the extension is not installed on the server. If the database is a managed service, the provider's docs list supported extensions; check that list too. Do not run `CREATE EXTENSION` on production without a backup and owner approval. Staging first.

## 5. What will not change

- No deletion of `/knowledge`, `KnowledgeLibrary.tsx`, `KnowledgeSource` rows or the API routes. They go behind the flag.
- `ContentCitation`, `GenerationAudit`, `PromptVersion`, `QualityStandard`, `Concept*` models and `source_authority_service` stay as they are.
- Old courses and cards keep working. No course text is rewritten in slice 1.
- No source text is copied into learner content. No `metadata_only` source is ever ingested. AWS Training or Skill Builder content is not ingested.
- No new Python or npm dependency in slice 1. No vendor logo or "official" wording (KB3).
- `FALLBACK_CHAINS` and text model routing in `ai_service.py` are untouched.
- No workflow file changes (the CI image change for pgvector is a separate owner or Lead step, see ADR-P15-001).

## 6. Owner inputs needed

1. Rights for each seeded source and each new source: licence text or link, and the level (`metadata_only`, `grounding_only`, `quote_with_attribution`, `redistributable`). Until given, all stay `metadata_only`.
2. Legal decision on CC BY-SA 4.0 ShareAlike for text grounded on AWS public docs. Default taken, owner may change: original writing plus attribution, no copied passages.
3. Any written agreement with AWS or another vendor that would allow training content. Default: none, not ingested.
4. Licences held for paid books and courses. Default: none, metadata only.
5. Which vendors first (P15 part B 1). Default taken, owner may change: AWS public docs and exam guides, then OWASP and NIST.
6. Access to the production Postgres for the read-only check in section 4, or its output.
7. Confirm the flag key name `kb.public_library` beside the existing `knowledge_library` (P06 flag owner).
8. Maximum copied run for the overlap guard. Default taken, owner may change: 12 consecutive words.

## 7. Risks

- A mistake in rights defaults could ingest text that is not allowed. Default is the safe value, and the helper is tested.
- Hiding the library changes what visitors see. The explain page and the flag give a one-step undo.
- Keyword retrieval is weaker than vectors. Task 9 adds vectors when the database allows.
- Not checked: the bodies of `AdminKnowledge.tsx`, `KnowledgeLibrary.tsx`, `quality_assurance_service.py`, and whether generators call `create_citation` for every card.

ADRs: `ADR-P15-001-embedding-store.md`, `ADR-P15-002-chunking.md`, `ADR-P15-003-rights-model.md` in this folder.
