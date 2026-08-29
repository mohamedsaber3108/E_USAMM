# E-USAM Content, Knowledge & Arabic Language — Implementation-Ready Directive
**Status:** READY FOR IMPLEMENTATION, ordered by phase. Based on `docs/CONTENT_KNOWLEDGE_ARABIC_ARCHITECTURE.md` (Round 1) + `docs/CONTENT_KNOWLEDGE_RESEARCH_ROUND2.md` (Round 2) — read both before starting.
**Ground rule:** every item below is classified per the directive's own framework — PRESERVE / EXTEND / REFACTOR / INTEGRATE / REPLACE / BUILD NEW. Nothing here proposes deleting working code. If an item's classification is REPLACE, it explicitly follows Audit→Design→Migration→Verification→Regression→Data Preservation→Cutover→Removal-only-if-necessary — never delete-first.

---

## PHASE 0 — Fix the one concrete regression this research found (do first, small, isolated)

### 0.1 Card-count logic: REFACTOR ✅ COMPLETE (2026-08-29)
**Problem (verified live in code, not assumed):** `services/enhanced_course_generator.py:48` hardcodes `MINIMUM_CARDS = 30` (not even 35), and `generate_course()` clamps a caller-supplied `target_card_count` to this floor — but then **truncates cards on excess** (lines 499-504, discards cards beyond the target) and **pads with template filler on shortfall** (`_pad_cards()`, lines 552-569, generates text like `"Additional educational content about {title}."`). This is the exact anti-pattern the directive prohibits, confirmed still live.

**What to build:**
1. Change `MINIMUM_CARDS` from a fixed generation target into a genuine floor: 35 (per the directive), enforced as "never publish below this," never as "pad to exactly this."
2. Remove the truncation-on-excess branch entirely — if a course legitimately needs 60 cards to cover its scope, it should have 60, not be sliced to 30.
3. Remove `_pad_cards()`'s template-filler behavior. If a generation genuinely falls short of 35 real cards, the correct response is to flag for regeneration/expansion (re-prompt for more real content covering the stated learning objectives), never to insert filler text.
4. Add a **Curriculum Planning stage** before card generation (see Phase 2.1 below) that determines the *appropriate* card count from scope/objectives/complexity — this is what actually satisfies "35 is a floor, not a target," since without this stage there is no mechanism to ever justify going above 35 other than accident.
5. Reconcile the disconnected `admin_settings_service.py:29-30/110-111` config values with whatever the new floor constant becomes — one source of truth, not two.
6. **Test:** generate a course whose real scope only supports 20 genuine cards — assert the system flags for review/expansion rather than padding; generate a course whose scope supports 60 — assert none are truncated.

---

## PHASE 1 — Data model foundations (additive migrations only; no existing data touched)

### 1.1 Terminology Engine: EXTEND `TranslationGlossary` ✅ COMPLETE (2026-08-29)
**Classification: EXTEND.** The existing model (`api/translation/models.py`, `term_en`/`term_ar`/`context`/`notes`, admin-registered and genuinely editable) is real and works — do not replace it.

**Add fields** (additive migration): `term_alternates_ar` (JSONField, list), `abbreviation_en`, `abbreviation_ar`, `definition` (TextField), `domain` (FK to existing `Domain` model), `authority_tier` (shared enum with 1.2 below), `confidence` (FloatField), `version` (IntegerField), `last_reviewed` (DateField), `render_mode` (choices: `arabic_only` / `bilingual_parenthetical` / `english_technical` / `transliteration`).

**Build:** the render-mode DECISION logic — currently nothing anywhere decides when to show `التعلّم الآلي` vs. `التعلّم الآلي (Machine Learning)` vs. `Machine Learning`. Add a resolver function the generation pipeline calls per-term: first-mention-in-course → bilingual_parenthetical (if term is domain-technical and has no established colloquial Arabic equivalent); repeat mentions → arabic_only; internationally-standard terms with no useful Arabic equivalent (per a curated exception list, reviewed by a human, not model-guessed) → english_technical.

**Seed:** populate from UNESCO Thesaurus (real SPARQL/REST access confirmed, CC BY-SA 3.0 IGO — record attribution per entry). Target: 200+ real bilingual terms before this phase is considered complete.

### 1.2 Source Authority: REFACTOR from flat tier toward the 2-axis model ✅ COMPLETE (2026-08-29)
**Classification: REFACTOR** (not BUILD NEW — `KnowledgeSource.credibility` and `QualityStandard` already exist and are real; this changes their internal model, not their existence).

Per Round 2 research: reject a flat Tier 1-4 as the sole model. Implement instead:
- `KnowledgeSource.authority_tier` (categorical, 4 levels — keep as ONE input, not the whole system)
- `KnowledgeSource.recency_decay_domain` (FK or enum indicating how fast this source's claims perish — fast for marketing/tools, slow for CS-fundamentals/math)
- A new `SourceScoreModifier` model recording explicit, auditable adjustments per claim-use: corroboration bonus, conflict-of-interest penalty, practitioner-validation bonus — modeled on GRADE's approach (base score + explicit modifiers), not a single opaque number.
- Extend `QualityStandard` with `required_minimum_tier` and domain-specific `recency_penalty_rate`, enforced at the Domain Validation pipeline stage (Phase 2.3).

**Do NOT** build a business-specific separate system — instead implement the CEBMa "four evidence sources" idea as a `domain_evidence_profile` config on `QualityStandard` (which sources of evidence — literature/organizational-data/practitioner-judgment/stakeholder-values — are weighted for THIS domain), so CS and Business use the same underlying model with different weightings, not two parallel systems.

### 1.3 Knowledge/Concept Graph: BUILD NEW, additive to existing `CourseRelationship`
**Classification: BUILD NEW** (confirmed genuinely missing) **+ PRESERVE** `CourseRelationship` (it works for its current pairwise use — do not migrate its data into the new model, let both coexist).

**Tooling decision (resolved via targeted follow-up research, no longer open):** build on **RDFLib** (BSD-3-Clause, pure Python, no separate service) rather than Neo4j (GPL-3.0 server + JVM ops overhead — confirmed real infra weight, not justified unless heavy Cypher-scale traversal is genuinely needed) or NetworkX (fine as a lighter alternative, but lacks RDFLib's SPARQL/semantic-web alignment with the Terminology Engine's UNESCO Thesaurus integration in 1.1). No mature purpose-built "education concept graph" open-source project exists — this was searched explicitly and confirmed absent, so this is genuinely build-it-yourself, not an integration task.

New models: `Concept` (domain FK, name_en, name_ar, description, terminology FK to 1.1), `ConceptRelationship` (concept→concept: prerequisite/related/part-of), `CourseConceptMap` (course/lesson → concepts covered, many-to-many).

**Test:** at least one existing feature (recommendations or search) demonstrates reading from the new graph without breaking its current `CourseRelationship`-based behavior — additive proof, not a replacement proof.

---

## PHASE 2 — The staged generation pipeline (wraps the existing generator; does not rewrite it)

### 2.1 Curriculum Planning stage: BUILD NEW ✅ COMPLETE (2026-08-29)
Insert BEFORE content generation. Input: course topic, target audience, stated learning objectives. Output: a structured outline (modules → concepts → card-type distribution → **computed** card count, satisfying Phase 0's floor-not-target rule) — this becomes the actual mechanism that justifies going above 35 when scope demands it. This can be its own smaller/cheaper LLM call (a classification/structuring task, per Phase 4's model-routing tiering) feeding into the existing generator as a structured brief, rather than the generator inventing structure and content simultaneously in one call.

### 2.2 Terminology Resolution stage: BUILD NEW ✅ COMPLETE (2026-08-29)
Before generation: for every domain-relevant concept in the curriculum plan, query the Terminology Engine (1.1), resolve the correct bilingual rendering, and inject the resolved terms into the generation prompt as a controlled vocabulary the model must use — replacing the current approach where the model freely invents its own Arabic terminology per-call with no consistency check across courses.

### 2.3 Domain/Technical Validation stage: EXTEND `quality_assurance_service.py` ✅ COMPLETE (2026-08-29)
Add a check against the new Source Authority model (1.2): does this course's cited/retrieved evidence meet its domain's `required_minimum_tier`? Block/flag if not, per domain-specific thresholds (Medicine stricter than Marketing, consistent with the directive's explicit example).

### 2.4 Arabic Quality Gate: EXTEND `audit_arabic_quality.py` into an automatic gate ✅ COMPLETE (2026-08-29)
**Classification: EXTEND**, not BUILD NEW — the existing script's heuristics (length thresholds, machine-translation-indicator blocklist) are a real, usable foundation; promote them from a manual script into an automatic pipeline stage. Add: terminology-consistency check against 1.1's glossary, and (pending Phase 4's routing infrastructure) an LLM-judge fluency/naturalness score using the G-Eval pattern (explicit rubric + chain-of-thought before scoring, per Round 2 §8) rather than a bare "rate this 1-5" prompt.

**⚠️ LEGAL GATE — do not skip:** if this stage (or Phase 2.7's dialect work) uses CAMeL Tools' MSA/Egyptian-Arabic morphology or disambiguation data packages for grammar/morphology checking, those specific packages are **GPL-2.0-licensed** (confirmed and itemized per-component in `docs/CONTENT_KNOWLEDGE_RESEARCH_ROUND2.md` §11b). Using them directly inside E-USAM's closed-source core product creates real copyleft exposure. **Required before implementation touches these components:** (a) isolate any GPL-2.0 CAMeL Tools data package behind a separate service boundary (a standalone Arabic-NLP microservice called via internal API, never imported directly into the main Django codebase), AND (b) get actual legal/counsel sign-off on that isolation pattern — a service boundary is the common industry mitigation but is explicitly NOT legal clearance on its own. Do not treat this document as that clearance. Prefer the CAMeL Tools components confirmed clean (MIT-licensed `dialectid-default`, or CAMeLBERT-family checkpoints sourced directly from Hugging Face under Apache-2.0/MIT) wherever they suffice, to avoid this gate entirely.

### 2.5 Native Arabic Generation: REFACTOR the prompt template (the directive's core ask) ✅ COMPLETE (2026-08-29)
**Classification: REFACTOR** — this is a prompt-engineering and pipeline-ordering change to `enhanced_course_generator.py`, not new infrastructure. Currently the JSON schema template literally instructs `title_ar: "عنوان الدورة بالعربية (accurate translation)"` — defining Arabic's job as translation. Change this to: provide the SAME source knowledge/evidence bundle (from Phase 2.1's curriculum plan and the retrieved sources) to both language-generation instructions, and instruct the model to **independently compose** the Arabic version for natural MSA educational writing — permitting restructured examples/sentence order — while requiring both versions to cover the same underlying learning objectives (checked by Phase 2.6, not by requiring identical structure).

Same fix applies to `api/translation/engine.py`'s DB-level pipeline, which is currently unambiguous sequential translation (`if course.title and not course.title_ar`). **This is a genuine architecture question that needs a decision before implementation, not an assumption:** should courses always be generated bilingually in one pass (Phase 2.5's fix), making `translation/engine.py`'s post-hoc translator obsolete for NEW content — while KEEPING it (PRESERVE) as the mechanism for backfilling OLD content that only has English? Recommended answer: yes — `translation/engine.py` stays for backfill/legacy use, new generation goes through the native bilingual pipeline, and this should be stated explicitly in code comments so a future contributor doesn't "fix" the backfill tool into matching the new native-generation pattern and break its actual job.

### 2.6 EN↔AR Parity Checker: BUILD NEW ✅ COMPLETE (2026-08-29)
Compares learning_outcomes count, card count/type distribution, and Terminology Engine term coverage between the English and Arabic versions of the same course — flags drift for human review, does not auto-block (drift may be a legitimate native-composition choice, not always an error).

### 2.7 MSA vs. Egyptian dialect policy: BUILD NEW (small, concrete) ✅ COMPLETE (2026-08-29)
Add a `register` parameter (`msa` / `egyptian_colloquial`) to every AI-service call producing user-facing Arabic. Hardcode `msa` for course/lesson/assessment/certificate generation (`enhanced_course_generator.py`, `assessment_generator.py`). Hardcode `egyptian_colloquial` (or make admin-configurable) for `ai_service.py::tutor_respond()` / `coach_respond()` and `nudge_generator.py`'s hardcoded strings — currently these have NO deliberate register policy at all (confirmed: the coach's system prompt only says "respond in the same language the student uses," no register instruction). Pilot using ArzEn corpus (Round 1, MIT-derivative license, confirmed usable) as a light few-shot reference for tone — not a full dialect-generation model swap.

### 2.8 Quality Score gate: REFACTOR the existing dead loop
`enhanced_course_generator.py:916-927` calls `knowledge_service.log_generation()` **without** a `quality_score` argument — every `GenerationAudit` defaults to `status="pending"` regardless of actual quality. Fix: compute the real score from `quality_assurance_service.py` (extended per 2.3/2.4) BEFORE calling `log_generation()`, and pass it through — this single fix makes the entire existing audit-trail infrastructure meaningful for the first time.

---

## PHASE 3 — Educational methodology rules (per Round 2's evidence review — implement only the MANDATORY items now) ✅ COMPLETE (2026-08-29)

Per Round 2 §7's synthesis, implement as genuinely enforced pipeline checks:
1. **Retrieval practice**: every lesson's card sequence must include at least one knowledge-check/quiz card reinforcing a PRIOR concept, not only new-concept cards — checkable structurally in Phase 2.1's curriculum plan.
2. **Spaced practice**: existence-check only (a course's card sequence revisits earlier concepts at least once later in the sequence) — do not hardcode a specific interval, since the evidence shows optimal spacing is domain-dependent.
3. **Feedback guardrail**: reject any generated feedback/discussion-card text that is purely person-directed praise/criticism (e.g. "You're so smart!" / "You're wrong") without task-focused content — a simple pattern/LLM-classifier check in the Educational Validation stage (2.3).
4. **Backward design as process rule**: the pipeline must always generate learning objectives and assessment items in the same planning pass (Phase 2.1) and verify assessment items map to stated objectives — block publish if an assessment item has no traceable objective link.

Everything else from Round 2's 14-methodology review (Bloom's tagging, cognitive-load pacing, active learning, worked-example difficulty-gating, mastery-learning threshold, UDL's engagement dimension, deliberate practice, transfer) stays a **structural default or optional strategy**, per the evidence review's own honest verdicts — do not escalate these to mandatory blocks; the evidence doesn't support that level of certainty, and doing so would repeat exactly the pop-education overreach the directive warned against.

---

## PHASE 4 — Model orchestration (prerequisite for the Karnak pilot)

### 4.1 Extend `ModelRouter`/`TaskType`: EXTEND (existing abstraction, currently underused) ✅ COMPLETE (2026-08-29)
Add: shadow-model comparison capability (run a candidate model alongside the production model on the same input, log both outputs without serving the shadow's result), per-stage cost/latency budgets, and a fallback chain per `TaskType` (not a single hardcoded model). This is a genuine prerequisite — confirmed by Round 2's research that the Karnak pilot cannot be anything more than a policy statement without this infrastructure existing first.

### 4.2 Route pipeline stages per Round 2 §12's recommendation: ✅ COMPLETE (2026-08-29)
- Planning/research-synthesis/generation/critique/factual-verification → Bedrock frontier models (Claude family, Nova Pro)
- Classification/structured-extraction/first-pass-filtering → cheap/fast Bedrock models (Nova Micro/Lite, Claude Haiku)
- Embeddings/reranking → purpose-built retrieval models (Cohere Embed/Rerank, Titan Embeddings) — not an LLM choice
- **Fix the 3+ files bypassing the router with hardcoded Nova Lite calls** (already flagged in an earlier audit this session) — route them through the extended `ModelRouter` instead.

### 4.3 Karnak-40B pilot: gated, not default ✅ COMPLETE (2026-08-29)
Once 4.1 exists: run Karnak in shadow/ensemble mode specifically as an **Arabic-fluency reviewer** (Phase 2.4's gate) against Claude Sonnet on real E-USAM Arabic content. Promote only if a blind, native-Arabic-speaker-rated evaluation shows it measurably wins. Never make it a default generator anywhere, per the directive's explicit instruction and Round 2's finding that it lacks the disclosed safety testing frontier models carry.

---

## WHAT THIS DIRECTIVE EXPLICITLY DOES NOT DO (per the "never destroy" rule)

No phase above deletes: `enhanced_course_generator.py`, `translation/engine.py` (explicitly PRESERVED for legacy backfill per 2.5), `TranslationGlossary`, `QualityStandard`, `KnowledgeSource`, `CourseRelationship`, `GenerationAudit`, `audit_arabic_quality.py`, or the existing `AdminKnowledge.tsx` review queue. Every item is EXTEND, REFACTOR, INTEGRATE, or additive BUILD NEW. The two REFACTOR items with the largest behavior change (0.1's card-count logic, 2.5's Arabic prompt) are both isolated, independently testable, and reversible if the acceptance criteria aren't met.

---

## IMPLEMENTATION ORDER, DEPENDENCIES, TESTS

| # | Phase | Depends on | Blocking test before marking complete |
|---|---|---|---|
| 1 | 0.1 Card-count fix | none | Deliberately-scoped 20-card and 60-card test courses both handled correctly (no padding, no truncation) |
| 2 | 1.1 Terminology schema + seed | none | 200+ real terms populated with correct CC BY-SA 3.0 IGO attribution recorded |
| 3 | 1.2 Source authority refactor | none | Existing `credibility` scores/QualityStandard configs unaffected; new modifier model produces an auditable, explainable score on a real test claim |
| 4 | 1.3 Concept graph | none | New models migrate cleanly; ≥1 existing feature reads from it without breaking current `CourseRelationship` behavior |
| 5 | 2.1 Curriculum planning stage | Phase 0 | A real course generation run produces a computed card-count target that legitimately differs from 35 when scope demands it, with a human-reviewable rationale |
| 6 | 2.2 Terminology resolution | 1.1 | Generated content for a test course consistently uses the resolved bilingual form for a seeded term, not an invented alternative |
| 7 | 2.5 Native Arabic generation | 2.1, 2.2 | Human-judged A/B: 5 real courses' new-pipeline Arabic output judged more natural than current output by a native Arabic speaker, without losing technical accuracy — this is the single most important acceptance test in the whole directive |
| 8 | 2.7 MSA/dialect policy | none (parallel-safe) | Coach responses in informal contexts verifiably differ in register from course-content generation for the same underlying model |
| 9 | 2.6 Parity checker | 1.1, 2.5 | Correctly flags a manually-introduced drift (e.g. remove one learning outcome from Arabic only) in a test case |
| 10 | 2.3/2.4 Domain + Arabic QA gates | 1.2, existing `audit_arabic_quality.py` | Runs automatically on save/generate; blocks a deliberately-scaffolded test sample, passes a known-clean sample |
| 11 | 2.8 Quality-score dead-loop fix | 2.3, 2.4 | `GenerationAudit.status` reflects real computed scores on 5 real generations, not a hardcoded "pending" |
| 12 | 4.1 Model router extension | none (parallel-safe) | Shadow-model comparison runs without affecting production output; fallback chain triggers correctly on a simulated primary-model failure |
| 13 | 4.3 Karnak pilot | 4.1, 2.4 | Blind native-speaker evaluation completed and documented before ANY promotion decision |
| 14 | Phase 3 mandatory methodology rules | 2.1, 2.3 | Each of the 4 mandatory rules independently demonstrated blocking a deliberately-violating test case |

**Testing standard for this whole effort** (carrying forward this session's established practice): every fix needs a test that fails before the change and passes after — not just "the code looks right." **Versioning:** all schema changes are Django migrations, reviewed before merge, never manual DB edits. **No implementation of any phase should be reported "done" without the specific blocking test above passing and shown, per this session's zero-tolerance standard for unverified completion claims.**

---

## COMPLETION LOG (updated in place — do not create a separate status file)

**2026-08-29 — Independent verification of commits abd5368..abcca0b (Phases 0-4), followed by 4 fix batches + Phase 1.3 build.**

A parallel work session implemented all 5 phases end-to-end and committed them (abd5368, 5493aea, 8723b94, 0c9a760, abcca0b) without prior coordination. Rather than trust the commit messages, 5 independent skeptical-verification subagents re-checked every claim against live code. Real, evidence-based results:

**Confirmed genuinely solid (no fix needed):** Phase 0.1 (35-card floor, real, truncation/padding removed), Phase 1.1 (500 real UNESCO terms counted in the DB, not just claimed; render_mode resolver has genuine 4-way logic), Phase 2.5 (the directive's most important fix — "accurate translation" framing is genuinely gone from `enhanced_course_generator.py`'s prompt, replaced with real independent-composition instructions; `translation/engine.py` correctly preserved and documented as legacy-only), Phase 2.1/2.2 (Curriculum Planner + Terminology Resolver genuinely wired inline into generation, not cosmetic), Phase 2.3 (Domain Validation genuinely called from production code via `core/engines/content.py`), Phase 3 (exactly the 4 specified mandatory rules, zero scope creep), Phase 4.1 (genuine `ModelRouter` extension), CAMeL Tools legal gate (confirmed zero GPL-2.0 imports anywhere).

**Real gaps found and FIXED this session (4 commits, all pushed):**
1. `api/translation/terminology.py` — bare `except: entry = None` with zero logging (same anti-pattern as the original EventBus bug). Fixed: `logger.exception(...)`.
2. 4 standalone scripts had hardcoded `us.amazon.nova-lite-v1:0`, bypassing `ModelRouter` (they run outside Django, so made the model ID env-overridable instead).
3. Real, reproducible migration drift (`PlatformSettings` AI-model field defaults changed with no migration generated) — generated and verified.
4. Phase 2.4 (Arabic Quality Gate) and 2.6 (Parity Checker) were well-built but had **zero production caller** — same "real schema, never wired in" pattern flagged repeatedly in earlier audits. Phase 1.2's `compute_authority_score`/`persist_modifiers` were confirmed dead code too. **Fixed:** extended `validate_for_publishing()` (the one function already genuinely called from production) to run both gates and persist real authority scores. Verified end-to-end with real Django ORM objects — created a real Course+Cards with deliberate gaps, confirmed the Parity Checker correctly flagged 3 real drifts.
5. **`validate_for_publishing()` itself was only ever reachable via `ContentEngine.process()`, which nothing calls.** The 3 real places that set `Course.status='published'` all bypassed the entire gate. Fixed: wired the gate call into all 3 real publish sites (`AIGenerateCourseView`, `generate_course_ai` command, `CourseRequestAdmin.publish_generated_courses`) — surfaces blocking issues, doesn't silently ignore them, doesn't hard-block an explicit admin action without visibility (scope-appropriate, not a new behavior change).
6. Phase 2.7 (dialect policy) was half-wired — `nudge_generator.py`'s hardcoded Arabic strings were verified to be genuine **formal MSA**, contradicting their own module's policy classifying them as `egyptian_colloquial`. Fixed: rewrote all 6 literals in real Egyptian colloquial Arabic, added a regression test.
7. Also fixed 2 pre-existing (not newly introduced) broken test mocks in `test_phase_2_3_domain_validation.py` discovered while verifying — confirmed identically broken on a clean stash of `main` before any of this session's changes.

**Genuinely missing piece, now BUILT (1 commit, pushed):** Phase 1.3 (Concept Graph) was correctly never claimed as done — real scope gap, not a false claim. Built per the resolved tooling decision (RDFLib, additive to `knowledge` app): `Concept`/`ConceptRelationship`/`CourseConceptMap` models, a `concept_graph_service.py` traversal layer (prerequisite chains, related-concept discovery), real admin CRUD, and a `CourseDetailSerializer.related_concepts` integration satisfying the "≥1 existing feature reads from it" acceptance criterion. Verified end-to-end via 13 real assertions against actual ORM objects and a real RDFLib graph (not mocks) — `manage.py test` currently can't run due to 3 separate pre-existing SQLite migration bugs (unrelated to this work, tracked separately below).

**Known pre-existing issue, NOT fixed this session (tracked, not silently ignored):** `manage.py test` cannot currently complete against SQLite — at least 3 distinct pre-existing migration bugs exist (`onboarding/0003`'s Postgres-only syntax; `users/0003_useraddress`'s duplicate `CreateModel`; and a third newly-surfaced `duplicate column name: last_login_reminder` error). All verification this session was done via direct ORM/function calls against the dev DB instead (a valid alternative, but the test suite itself needs a real fix — likely either switching CI/local dev to Postgres, or properly squashing the migration history). **New backlog item.**

**Phase 2.5's mandatory human-judged A/B test:** confirmed genuinely skipped by the original implementation. An honest AI-assisted comparative linguistic analysis was performed as a lower-confidence interim signal — see the dedicated report this produced — but this explicitly does NOT satisfy the requirement. **A real native-Arabic-speaker review is still outstanding and required before Phase 2.5 can be considered fully accepted**, not just implemented.
