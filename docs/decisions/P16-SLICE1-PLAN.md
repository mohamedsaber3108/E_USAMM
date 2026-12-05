# P16 Slice 1 Plan: Knowledge Canon and USAM Quality Bar

Base: main 1f1da39. Branch: eusam/docs-p16-plan. Docs only: no code, tests or migrations changed.

Method: read `docs/kiro-pack/P16_KNOWLEDGE_CANON_AND_QUALITY_BAR.md`, `01_GLOBAL_RULES.md`, `02_FINAL_DECISIONS.md` (KB1 to KB4) and `07_CONSISTENCY_AND_OWNERSHIP.md` (P16 and P17 addenda). Then read real code: `backend/api/knowledge/models.py`, `knowledge/migrations/0002` (standards part) and `0003`, `backend/services/{quality_assurance_service,knowledge_service,source_authority_service (names),arabic_quality_gate (names),methodology_rules,parity_checker (names),enhanced_course_generator (hooks)}.py`, `backend/api/core/engines/content.py`, `backend/api/courses/{views_ai_generator,admin}.py`, `generate_course_ai.py`, the head of `audit_course_content.py`, `audit_course_quality_deep.py`, `audit_arabic_quality.py`, `backend/pyproject.toml`. Branches read through `git show` and three-dot diff: `origin/eusam/feat-p15-task2` (rights, chunks, ingest) and `origin/eusam/feat-p02-quality-rules` (card rules). Not read: bodies of `arabic_quality_gate.py`, `parity_checker.py`, `source_authority_service.py` past the names, the seed source rows, `AdminKnowledge.tsx`. Nothing was run: no tests, no database, no browser. Status docs were not trusted. `backend/MODEL_QA_AUDIT_2026-08.md` was used only as a pointer, and its claim F4 was re-checked in code (see section 1).

Both P15 and P02 branches are cut from old bases and are not merged. Their code is a dependency, not a fact about main. This plan marks each use as "needs P15 merged" or "needs P02 merged".

## 1. PART A classification

| Task | Status | Evidence |
|---|---|---|
| 0 `KnowledgeSource` tier, credibility, decay | REAL | `knowledge/models.py` `source_type`, `credibility`, `authority_tier`, `recency_decay_domain` |
| 0 GRADE-style score | REAL | `services/source_authority_service.py`: `BASE_SCORES`, `DECAY_RATES`, `compute_authority_score`, `persist_modifiers`, `compute_evidence_weighted_score`. Only caller is `validate_source_authority` (`quality_assurance_service.py:676`). `compute_evidence_weighted_score` has no caller found. |
| 0 `QualityStandard` fields named in the pack | REAL | `models.py:237-300`. All seven fields exist. |
| 0 `ContentCitation`, `GenerationAudit`, `PromptVersion`, `Concept`, `ConceptRelationship`, `CourseConceptMap` | REAL | `models.py`. `concept_graph_service.py` reads the concept map. `CourseConceptMap` is written nowhere in code outside admin (grep). |
| 0 "~50 seeded courses" | NOT CHECKED | no course count was queried |
| A1 13 canon domains | PARTIAL, conflict | Existing `Domain` slugs are different and not one list. Standards are seeded for 12 slugs (`0002:699-712`: ai-ml, programming, business, marketing, design, data, cybersecurity, soft-skills, productivity, entrepreneurship, freelancing, personal-dev). Other slugs are created by simulation seed commands (`seed_missing_domains.py`: product-management, project-management, sales, finance, ux-ui-design, software-engineering ...). No `Domain` rows are created by a migration, so the standards seed skips any slug that is missing (`Domain.objects.filter(slug=...).first()`). See ADR-P16-003. |
| A2 `kb_canon.yaml` and `seed_knowledge_canon` | MISSING | no `canon/` folder, no management command in `backend/api/knowledge/` (no `management/` folder) |
| A2 YAML parsing | MISSING | `pyyaml` is not in `pyproject.toml`. It may arrive through another package. Not verified. See ADR-P16-002. |
| A2 `allowed_use` and `license_url` fields | MISSING on main, REAL on P15 branch | main has only free-text `license`. `feat-p15-task2` adds `allowed_use` (default `metadata_only`), `visibility`, `license_url`, `rights_reviewed_*`, `ingestion_revoked_at`, `ingestion_allowed()`, migration `0007_p15_rights_and_chunks.py`. |
| A2 `refresh_policy` | MISSING | not on main, not on the P15 branch |
| A3 `KnowledgeAsset` | MISSING | no such class. Depends on chunks (P15 branch) and on TermBase (P17, not built). |
| A4 `QualityStandard` seeds | PARTIAL | Rows exist for 12 slugs, with min_sources, min_score, min_cards, outcomes, peer review and temperature set. The three Phase 1.2 fields (`required_minimum_tier`, `recency_penalty_rate`, `domain_evidence_profile`) are empty on seeded rows: migration 0002 never sets them. |
| A4 `max_ai_temperature` is enforced | MISSING | stored and returned by `knowledge_service.get_quality_standard`, but no generator reads it. The generator uses its own `self.TEMPERATURE` (`enhanced_course_generator.py:~980`). |
| A5 gate runner | PARTIAL | `QualityAssuranceService.validate_for_publishing` (`quality_assurance_service.py:704`) already returns `valid`, `blocking_issues`, `warnings` and runs: completeness, balance, translations, evidence score, citation count, peer review, source tier, Arabic gate, EN/AR parity. It is the base to extend (ADR-P16-001). |
| A5 gate 1 grounding coverage | PARTIAL | `calculate_evidence_score`: counts citations and share of knowledge cards with a citation (a 30 percent hint, not a block). No sentence-level mapping. The generator cites the sources it used at course level only (`enhanced_course_generator.py:971`), with no card-level or claim-level link. |
| A5 gate 2 faithfulness | MISSING | no judge or RAGAS code. No ragas or similar dependency. |
| A5 gate 3 originality and rights | MISSING on main | no overlap guard on main. P15 plan task 8 owns it. |
| A5 gate 4 freshness | PARTIAL | the recency penalty is in `compute_authority_score`. No threshold, no 6-month re-verify, no scheduled scan. |
| A5 gate 5 pedagogy | PARTIAL, unwired | `methodology_rules.validate_methodology_rules` exists with four rules but has no caller outside tests (grep). It needs a curriculum plan dict that existing courses do not store. `card_quality_rules.py` on `feat-p02-quality-rules` adds face words, ICAP share, graded-item objective, concept and feedback, option parity, and hooks into `validate_for_publishing` as warnings unless `CARD_QUALITY_BLOCKING`. No "at least 2 misconceptions" rule exists anywhere. |
| A5 gate 6 assessment quality | MISSING | no p-value or discrimination code. P02 plan ADR-P02-006 defers item analysis. |
| A5 gate 7 Arabic parity | PARTIAL | `arabic_quality_gate.validate_arabic_quality` and `parity_checker.check_parity` run inside `validate_for_publishing`. Parity checks counts and terms (dimensions: outcomes, card coverage, type distribution, terminology), not meaning. No back-translation judge. The LLM fluency judge exists but is off by default (`run_llm_judge=False`). |
| A5 gate 8 accessibility | MISSING | no alt-text or caption check for generated media in the QA service |
| A5 gate 9 human review | BROKEN | the check reads `getattr(course, "is_peer_reviewed", False)` (`quality_assurance_service.py:771`). Grep finds no `is_peer_reviewed` field on `Course` or anywhere else. So every domain with `require_peer_review=True` (ai-ml, data, cybersecurity in the seed) can never pass this gate. The test at `courses/tests.py:885` sets the flag on a mock or the course, not checked. |
| A5 gate 10 learner outcomes | MISSING | P09 owns it |
| A5 "published only if all pass" | PARTIAL | enforced only in `views_ai_generator.py:~101` (422, with `force=true` override and no reason or audit row). Not enforced in: `courses/admin.py:~967` bulk publish (runs the gate, then publishes anyway and counts the failures), `generate_course_ai.py:~115` (publishes despite issues, prints a warning), `ContentPipeline.publish` in `core/engines/content.py` (no gate call; `validate` swallows any QA exception and returns valid). Plain status edits in admin were not checked. |
| A5 stored scores per object | PARTIAL | `GenerationAudit.quality_score` exists but `log_generation` is called without it (`enhanced_course_generator.py:983-995`). Finding F4 of `MODEL_QA_AUDIT_2026-08.md` is still true on main. Also `log_generation` marks `auto_approved` at 70 or more, so a stored score would set `auto_approved`, not a human `approved`. |
| A5 Quality Index and badge | MISSING | no field, no endpoint |
| A6 golden sets, expert panel, feedback tickets | MISSING | no model, no test harness. `PromptVersion` exists. |
| A7 admin tabs | PARTIAL | `AdminKnowledge.tsx` exists. Body not read. No canon, rights, quality or golden-set tab can exist yet. |
| A7 monthly job | MISSING | `django-crontab==0.7.1` and `django-rq` are installed (`pyproject.toml:14,22`). No knowledge job found. |
| A8 tests | MISSING | `backend/api/knowledge/` has no test file on main. Quality tests exist in `services/tests/` (phases 1.2, 2.3 to 2.7, 3) and `api/courses/tests.py:~790-930`. |

Existing audit tooling (reuse, do not duplicate):

| Script | What it does | Use in P16 |
|---|---|---|
| `backend/audit_course_content.py` | scans seed files for placeholder text | keep as a pre-seed check |
| `backend/audit_course_quality_deep.py` | parses seed `COURSE` and `CARDS`, checks per-type fields and lengths | keep. It reads files, not the database. |
| `backend/audit_arabic_quality.py` | counts Arabic coverage of simulations in the database | keep. Simulations only, not courses. |
| `backend/services/quality_assurance_service.py` | publish gate | base of the Bar (ADR-P16-001) |

None of them measures grounding, rights, freshness or review. P16 adds one read-only command that calls the gate on every course (task 8). It does not add another standalone `audit_*.py`.

## 2. Conflicts found and the rule taken

1. **Peer review gate is dead.** See gate 9. Rule taken: take the review fact from `GenerationAudit` (status `approved`, `reviewed_by` set), which exists, instead of adding a field on `Course` (ADR-P16-004).
2. **Seeded minimum cards are below the floor.** Migration 0003 changed only the field default to 35. Seeded rows hold 20 to 35 (`0002:700-711`). `validate_for_publishing` takes `min_cards_per_course` from the standard, so a soft-skills course with 20 cards can pass the card-count block. The planner and generator enforce 35 at creation (`curriculum_planner.py:21`, `enhanced_course_generator.py:48`), and `test_card_count.py:38` pins it. The repo rule is "minimum 35, not a fixed target". Rule taken: the gate uses `max(standard value, 35)` and never lowers it. No row is edited by slice 1, and no card count is forced to equal 35. Owner may change the seeded rows later in admin.
3. **Temperature seeds clash.** Pack A4 gives cybersecurity 0.3 and software 0.4. Seeded rows hold 0.6 to 0.85. Nothing reads the value, so changing it has no effect today. Rule taken: do not overwrite admin or seeded values (pack A4 says "update only where empty"); record the pack values in the canon file as proposals.
4. **Domain names.** Pack uses 13 canon names; the database uses other slugs, and standards are seeded for only 12 existing slugs. Rule taken: a mapping table inside the canon file, no new `Domain` rows from code (the pack says create only via admin) (ADR-P16-003).
5. **Gate enforcement differs by route.** One route blocks, three do not. Rule taken: one function decides, flag-controlled mode `warn` (default) or `enforce`, same pattern as `CARD_QUALITY_BLOCKING` on the P02 branch. No existing route changes behaviour in slice 1 while the mode is `warn`.
6. **Override has no reason and no audit.** Pack 07 says an override needs a reason and an audit log. `force=true` has neither. Rule taken: task 5 adds both.
7. **YAML versus JSON.** Pack names a YAML file. No YAML dependency is declared. Rule 8 of the pack needs an approved dependency entry first. Rule taken: slice 1 uses a JSON file. YAML can follow when the owner approves (ADR-P16-002).
8. **Canon licences are assumptions.** Pack A2 says every unverified licence starts `metadata_only`. Rule taken: every canon row starts `metadata_only` and unreviewed, including rows the pack marks `grounding_only` after verify. Nothing is ingested by the seed.
9. **`allowed_use` does not exist on main.** Rule taken: the canon seed command stays inside fields that exist on main and uses P15 fields only when they exist (attribute check). Full use waits for P15 task 1 on main. Order is in section 3.
10. **Pack says "pilot courses pass the Bar" as the gate.** With no chunks, gates 1 to 3 cannot be measured. Rule taken: they report `not_run` with a reason, never `pass`. A missing check must not look green.
11. **Course count wording.** The brief says "minimum 35, not a fixed target". In code this is cards per course. Nothing in P16 sets a course count. The canon and the Bar never fix a number of courses or pad a course to 35.

## 3. Ordered tasks (small, additive, one PR each)

| # | Task | Files | Migration | Tests |
|---|---|---|---|---|
| 1 | Fix the human review gate: read the fact from the latest `GenerationAudit` of the course (status `approved`, `reviewed_by` set). Keep `is_peer_reviewed` as an accepted legacy source if a field ever appears. | `services/quality_assurance_service.py` | No | Domain with peer review and no approved audit: blocked. With approved audit and reviewer: passes. `auto_approved` does not count. |
| 2 | Floor for card count in the gate: `max(standard, 35)`. | `services/quality_assurance_service.py` | No | Standard with 20 and a 30-card course: blocked. 35 cards: passes. 50 cards: passes. No padding code. |
| 3 | Store the gate result: write `quality_score` and a `quality_bar` block (gate id, status, detail) into the course's `GenerationAudit.metadata` after each `validate_for_publishing`. Do not set `auto_approved` from it. | `services/knowledge_service.py` (new helper `record_quality_result`), `quality_assurance_service.py` | No | Result stored; repeated runs update one record; status unchanged. |
| 4 | Gate registry `services/quality_bar.py`: wraps the existing checks as numbered gates with a status of `pass`, `warn`, `fail` or `not_run`. Gates 1 (citation share only), 4 (tier and decay), 5 (P02 card rules if present, methodology rules for card lists), 7, 9 are live. Gates 2, 3, 6, 8, 10 return `not_run` with a reason. Mode by setting `QUALITY_BAR_MODE` (`warn` default, `enforce`). `validate_for_publishing` adds the `quality_bar` key. | `services/quality_bar.py` (new), `quality_assurance_service.py` | No | Each gate on a fixture course; `not_run` is never counted as pass; mode `warn` adds warnings and no blocking issue; `enforce` blocks on `fail`. |
| 5 | One publish decision for all routes: admin bulk publish, the management command and the AI generator call one helper. In `enforce` mode they block. An override needs a reason text and writes `core.AdminAuditLog`. Mode `warn` keeps today's behaviour. | `views_ai_generator.py`, `courses/admin.py`, `generate_course_ai.py`, `services/quality_bar.py` | No | Blocked course stays draft in every route; override without reason refused; audit row written. |
| 6 | Canon file `backend/api/knowledge/canon/kb_canon.json` (the pack seed table, mapping to existing slugs, `locale` for Egypt rows) and command `seed_knowledge_canon` with `--dry-run`. Upsert by `isbn_doi`, then `url`, then title. Fills empty fields only. Never deletes or overwrites admin edits. Every row is `metadata_only` and unreviewed. | `knowledge/canon/kb_canon.json`, `knowledge/management/commands/seed_knowledge_canon.py` (new, with `__init__.py` files) | No | Run twice: no new rows. Admin-edited field kept. Dry run writes nothing. No row gets a level above `metadata_only`. |
| 7 | QualityStandard fill: same command, option `--standards`. Sets only the three empty Phase 1.2 fields for rows that exist, from pack A4, using the slug mapping. Skips a missing `Domain` and reports it. | same command, canon file | No | Empty field filled; set field kept; missing domain reported, not created. |
| 8 | Read-only report command `quality_bar_report`: runs the registry on every active course and prints counts per gate and per domain as JSON. No writes. Gives the baseline before any enforce. | `knowledge/management/commands/quality_bar_report.py` (new) | No | Fixture courses; output counts match; no database write. |

Slice 1 = tasks 1 to 8. Tasks 1 and 2 are bug fixes and can go first. Task 4 needs P02 `card_quality_rules.py` only through an import guard (absent module means gate 5 uses methodology rules only). Tasks 6 and 7 use P15 fields only if they exist; with P15 merged first, task 6 also sets `allowed_use=metadata_only` explicitly.

Later slices (not in slice 1):
- Slice 2: `KnowledgeAsset` model (ADR-P16-005), asset drafting from chunks with human review, per-objective asset quota check.
- Slice 3: claim-level grounding and faithfulness judge (gates 1 and 2), overlap guard use (gate 3, from P15 task 8).
- Slice 4: Quality Index field and course page badge behind a flag; golden sets and CI regression; freshness job (django-crontab or rq); admin tabs; expert panel; feedback tickets.
- Gates 6, 8, 10 follow P14, P17 and P09.

New dependencies in slice 1: none. YAML, RAGAS and any LLM-judge library need a `DEPENDENCIES.md` entry first.

## 4. What will not change

- `source_authority_service.py`, `ContentCitation`, `GenerationAudit` fields, `QualityStandard` fields, `PromptVersion`, `Concept*` models: no edits (pack 07: reuse, never replace).
- No existing seeded standard value is overwritten (minimum cards, temperature, peer review).
- No course, card or source row is deleted or rewritten. No course text changes.
- No source text is ingested by P16 slice 1. No licence is raised above `metadata_only`.
- No publish route changes behaviour while `QUALITY_BAR_MODE` is `warn`.
- No fixed course count and no card padding. The 35-card floor stays a floor.
- No workflow file changes. No vendor logos. No "official" wording (KB3).
- No new `Domain` rows from code.

## 5. Owner inputs needed

1. Licence and level for each canon source (same input as P15 owner input 1). Default taken, owner may change: all `metadata_only`.
2. Approve a YAML parser, or keep the JSON canon file. Default taken, owner may change: JSON.
3. Who may mark a course as peer reviewed (admin role names) and who the content managers are for the 10 percent sample. Default taken, owner may change: any staff with the content permission, recorded as `reviewed_by`.
4. Gate thresholds from the pack (90 percent grounding, 0.9 faithfulness, 6-month re-verify, p between 0.2 and 0.9). Default taken, owner may change: use the pack values as written; they apply only when the gate can be measured.
5. When to move `QUALITY_BAR_MODE` from `warn` to `enforce`. Default: after the report from task 8 is read by the owner.
6. First flagship domain (pack part B 1). Default taken, owner may change: cloud/AWS-aligned track and data analysis.
7. Whether to raise the seeded minimum cards (20 to 30) to 35 in admin. Default: not changed by code.
8. Whether `max_ai_temperature` should be enforced by the generators. Default: not in slice 1.
9. Real course count and domain list from the production database (read-only query), to check the mapping in the canon file.

## 6. Risks

- Today a course with failed checks can be published by three routes. Slice 1 reports this and gives the switch, but does not turn it on. The owner decides when.
- `not_run` gates may be read as a pass by a reader. The report prints them as `not_run` in their own column.
- The canon file can hold a wrong licence assumption. The safe default and the review stamp limit this.
- P15 and P02 code is on unmerged branches. If they change shape before merge, tasks 4, 6 and 7 need a small update.
- Not checked: bodies of `arabic_quality_gate.py` and `parity_checker.py`, `AdminKnowledge.tsx`, the seed source rows, production data (course count, domain slugs, which standards exist), whether admin status edits bypass the gate, whether `courses/tests.py:885` tests peer review against a real field.

ADRs: `ADR-P16-001-quality-bar-on-existing-gate.md`, `ADR-P16-002-canon-file-format.md`, `ADR-P16-003-domain-mapping-and-standards-fill.md`, `ADR-P16-004-peer-review-source.md`, `ADR-P16-005-knowledge-asset-later.md` in this folder.
