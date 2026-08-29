# E-USAM Content, Knowledge & Arabic Language Foundation
**Status:** AUDIT + PROPOSED ARCHITECTURE — awaiting review before implementation
**Generated:** 2026-08-29, via deep multi-agent audit of the real codebase + external research (sources cited)
**Companion to:** `docs/PROJECT_MASTER_PLAN.md` (general platform state/backlog — this document is scoped specifically to the Content/Knowledge/Arabic directive)
**Directive compliance note:** per the directive's explicit instruction, this document is audit + plan only. No implementation has started. Every claim below is sourced to a specific file:line or an external citation — nothing here is assumed.

---

## PART 1 — WHAT EXISTS TODAY (audited, not assumed)

### 1.1 The generation pipeline is a single LLM call, not a multi-stage system
**Verdict: the directive's 14-stage pipeline (Research→Evidence→Source Evaluation→...→Publication) does not exist. What exists is 1 call + light pre/post processing.**

- `backend/services/enhanced_course_generator.py::_generate_complete_course_content()` (lines 145-467) builds one system prompt + one user prompt and fires a single `self._ai_service._call_api(...)` (line 431) that returns a full JSON blob — course metadata AND every card (knowledge/quiz/action/discussion/power) in one shot, parsed at line 447.
- `assessment_generator.py` and `simulation_ai_service.py` follow the identical "one prompt in, one JSON blob out" shape.
- The only real "extra steps" are: pre-call context loading (`knowledge_service.get_sources_for_topic`, injects source snippets into the prompt) and post-call validation/padding (`_validate_and_enhance_course_data`) — these are prompt enrichment and output sanitation, not independent, inspectable pipeline stages with their own pass/fail gates.
- **Confirmed dead loop:** `enhanced_course_generator.py` calls `knowledge_service.log_generation()` (lines 916-927) **without passing a `quality_score`**, so every `GenerationAudit` record defaults to `status="pending"` regardless of actual content quality. The audit trail exists, but nothing computed at generation time ever feeds into it — it's a log, not a gate.

### 1.2 Terminology handling: a real but minimal flat glossary, not a Terminology Engine
**Verdict: PARTIAL.** `backend/api/translation/models.py` defines `TranslationGlossary`: `term_en`, `term_ar`, `context` (free text, not a domain FK), `notes`. It IS Django-admin-registered and editable — real, not decorative. But it has **no** alternates, no abbreviations, no formal definition field, no domain/subdomain FK, no authority/confidence/version tracking, and — critically — **nothing in the generation or translation pipeline actually queries it to decide bilingual rendering** (Arabic-only vs. Arabic+English vs. English-technical-term vs. transliteration). The directive's example (`التعلّم الآلي (Machine Learning)`) does not render anywhere in the live product.

### 1.3 Source authority: exists, but flat and structural — not the tiered system the directive demands
`backend/api/knowledge/models.py::QualityStandard` is real, domain-aware (OneToOne to `Domain`), and admin-controllable — but it governs **structural/count metrics** (min sources per course, card-distribution targets, min quality score threshold) not a **Tier 1-4 source-authority classification**. There is no field anywhere distinguishing "official government/peer-reviewed" from "blog/forum" — `KnowledgeSource.credibility` is a flat 1-5 integer with no tier semantics or domain-specific evidence *requirements* (e.g. "Medicine requires Tier 1 only" is not expressible today).

### 1.4 Knowledge Graph / Concept Graph: does not exist
The only relationship model found is `backend/api/onboarding/models.py::CourseRelationship` — a directed edge between two `Course` rows only (`source_course` → `target_course`, flat `relationship_type` choice: prerequisite/alternative/complementary/next_step, plus a `strength` float). This is a **flat pairwise link table**, not a graph connecting Domain→Topic→Concept→Prerequisite→LearningObjective→Course→Lesson→Assessment→Skill. No `Concept` model exists at all.

### 1.5 Quality scoring exists; a *distinct* Arabic Quality Gate does not
`services/quality_assurance_service.py::calculate_quality_score()` is real and does check structure/card-distribution/counts — but has no Arabic-specific dimension (grammar, naturalness, RTL correctness, terminology consistency, cultural appropriateness) as the directive requires. The only Arabic-specific check found anywhere is `backend/audit_arabic_quality.py::assess_arabic_quality()` — a **standalone diagnostic script**, not wired into any save/publish workflow, that does basic heuristics: length thresholds and a small blocklist of literal-translation "tells" (poor transliterations, overuse of passive `تم` construction). It has to be run manually; nothing calls it automatically.

### 1.6 Admin control: real where it exists, but covers a small fraction of the directive
`AdminKnowledge.tsx`'s Review Queue tab genuinely works — real `useQuery`/`useMutation` against `GenerationAuditViewSet`'s `pending-review`/`review` DRF actions, with working Approve/Reject buttons. `TranslationGlossary` and `QualityStandard` are both Django-admin-editable (not React-admin, but real and functional, not decorative). **But**: terminology-authority-tier config, domain-specific evidence-requirement config, knowledge-graph management, and model-routing config have **no admin surface anywhere** because their underlying data models don't exist yet.

### 1.7 THE CENTRAL FINDING — Arabic generation is confirmed literal translation, not native composition
This is the single most important finding in this audit, and it directly contradicts the directive's core requirement (§3-4). Verified via direct code read of both dominant content-creation paths:

**Path A — the DB-level translation pipeline (`backend/api/translation/engine.py`)** is unambiguous, sequential, post-hoc translation:
- `translate_course()` (lines 205-316) only fires `if course.title and not course.title_ar` — it *requires* an existing English field as its source.
- The auto-trigger signal (`signals.py:22`) fires on `Course` save only `if instance.title and not instance.title_ar` — English is written first, Arabic follows as a translation job afterward, always.
- `translate_json_details()` literally instructs the model: `"Translate this educational card details JSON from English to Arabic"` (line 159).

**Path B — the AI course generator (`enhanced_course_generator.py`)** is a partial exception in mechanism (both languages ARE generated in the same LLM call, not a separate translate-after-write step) but is still **translation-framed in its own prompt**: the JSON schema template literally labels the Arabic field as `"عنوان الدورة بالعربية (accurate translation)"` and instructs `learning_outcomes_ar` to have "(same count as English)" — i.e., the model is explicitly told to mirror the English content, not independently compose from source knowledge. This is "generate both simultaneously, but Arabic is still defined as a faithful mirror of English," not the directive's demanded "Source knowledge → Arabic conceptual understanding → native Arabic composition."

**Conclusion: by the directive's own definition, the platform is currently doing exactly what §4 explicitly forbids** — even where it looks like joint generation, Arabic's job is defined as accurately translating English, never as an independently-reasoned composition from the same source knowledge.

### 1.8 MSA vs. Egyptian dialect: no deliberate separation exists
No code found anywhere that decides "use MSA here, Egyptian dialect there" as a deliberate policy. `ai_service.py::tutor_respond()`'s system prompt says only "Respond in the same language the student uses" — no register/dialect instruction at all. Whatever dialect register the AI coach or nudge messages land in today is emergent from model defaults, not intentional platform policy. This is a real, currently-unaddressed gap against directive §9.

### 1.9 No EN↔AR parity/drift detection exists
Confirmed: zero automated implementation. No code compares the English and Arabic versions of the same course/lesson for missing concepts, terminology drift, or missing examples/assessments.

---

## PART 2 — EXTERNAL RESOURCE RESEARCH (with explicit licensing verification, per the directive's mandate)

### 2.1 Terminology sources

| Source | Access | License | Verdict |
|---|---|---|---|
| **UNESCO Thesaurus** | Real, live SKOS/RDF dataset with a working **SPARQL endpoint** and a Skosmos-based **REST API** — genuine programmatic access confirmed via UNESCO's own documentation and independent corroboration (FAO AIMS case study) | **CC BY-SA 3.0 IGO** — genuinely open, but ShareAlike: a *modified/derivative dataset* built from it must be released under a compatible license. Querying/displaying it live (not redistributing a static copy) avoids most of this concern. | **Best candidate — real API, clear license, real Arabic concept coverage.** Start here. |
| **UNTERM** (UN terminology DB) | No API, no bulk export confirmed — web interface only | UN copyright notice, rights reserved, reuse terms unclear/unstated | Manual reference only — do not build automated ingestion on it |
| **ArabTerm** | No official API; only an unofficial, legally-unverified scrape found | Rightsholder (ALECSO/BCA) has not published open-data terms | Do not ingest without direct permission from ALECSO/BCA first |

**Recommendation:** UNESCO Thesaurus is the one source in this category worth building against now — real API, real Arabic coverage, clear (if ShareAlike) license. UNTERM and ArabTerm are reference-only until/unless a direct licensing conversation happens.

### 2.2 Arabic NLP tooling

| Resource | Status | License | Verdict |
|---|---|---|---|
| **CAMeL Tools** (NYU Abu Dhabi) | Actively maintained — the most current, well-supported option of this group | **Mixed and must be checked per-component**: MIT for the code itself, but GPL-2.0 for the Egyptian/MSA morphology databases, CC-BY for the Gulf DB, and a paid LDC license gate for at least one data component | **Top pick for morphology/diacritization/normalization/dialect-ID** — but audit which specific sub-resource (code vs. which DB) any given feature actually depends on before shipping, since the license varies within the toolkit itself |
| **Masader** | Actively maintained catalog (~1,150 datasets, 25+ metadata attributes per entry) | GPL-3.0 for the catalog/code itself; license varies per cataloged dataset (Masader is a *discovery layer*, not a dataset) | Good as a **discovery/reference layer** to find candidate Arabic datasets — not itself a data source |
| **ASCAT** | Small, narrow (~500 abstracts), scientific MT-evaluation benchmark | Apache 2.0 | Useful only as an **evaluation set** for scientific-Arabic translation quality — not a core dependency |
| **Alkhalil** (morphological analyzer) | Abandoned since ~2017 | Paper is CC BY-NC-ND (non-commercial, no-derivatives) | **De-prioritize** — stale and license-restrictive |
| **ARBML** (raw tools repo) | Stale, functionally superseded by CAMeL Tools | — | De-prioritize |
| **Egyptian Arabic dialect resources** — 3 concrete options found: | | | |
| — ArzEn corpus | Available | MIT-derivative | **Best pilot candidate for the AI coach's Egyptian-dialect layer** — clean commercial license |
| — Egyptian Arabic Wikipedia dumps | Available | CC BY-SA | Usable, but representativeness of Wikipedia text vs. real conversational Egyptian Arabic is a real caveat |
| — MagicHub Egyptian speech corpus | Available | **CC BY-NC-ND** | **Blocked for commercial use** — do not integrate |

**Recommendation:** CAMeL Tools (with per-component license auditing) for core Arabic NLP infrastructure, Masader as a discovery layer when sourcing new datasets, and ArzEn as the concrete starting point for an intentional Egyptian-dialect coaching layer (directive §9).

### 2.3 Open Educational Resources — Arabic coverage is honestly sparse
- **OpenStax**: mid-transition from mixed CC BY / CC BY-NC-SA to a library-wide **CC BY-NC-SA 4.0** (verify per-title — some legacy titles remain CC BY 4.0, which *does* permit commercial reuse; the newer default does not without a separate permission request). **No official Arabic edition exists.** The only Arabic exposure found is an unofficial, non-affiliated initiative (Universal Open Textbook Initiative, ~79-95 titles, DeepL machine-translated with partial human review) — small-scale and quality-variable, not a reliable foundation.
- **MIT OpenCourseWare, OER Commons, Open Textbook Library**: standard OER licensing caveats apply (verify per-item; OCW is typically CC BY-NC-SA). **No meaningful official Arabic-language content confirmed in any of them.**
- **Honest assessment (directly answering the research brief's key question):** there is **not currently enough usable, well-licensed Arabic OER content** to build a meaningful Arabic Knowledge Library primarily from existing open resources. The platform's Arabic content strategy must rely primarily on **original AI-assisted generation, validated against English-language authoritative sources** (per Part 3's pipeline below) — not on translating/importing a large pre-existing Arabic OER corpus, because one doesn't yet exist at the scale or quality this platform needs. This should be treated as a real strategic gap in the Arabic-education ecosystem broadly, not a shortfall specific to this platform's research effort.

### 2.4 Model orchestration — Karnak-40B-v1.0 (evaluated earlier this session, folded in here)
Depth-extended Qwen3-30B-A3B-Instruct base (~40.7B params), Arabic-optimized tokenizer, Apache 2.0 license (genuinely permissive), ~20K token safe context (some trackers report a larger inherited window — treat 20K as the vendor's stated safe limit), self-hostable via vLLM (~27GB VRAM at Q4 quantization, ~80-100GB for full bf16). **Important caveat also already surfaced:** independent reporting (Middle East Observer, THE PUNDIT) found Karnak has **no public technical paper, no disclosed training-data description, no published benchmark methodology, and no factuality/safety testing** — a real transparency gap versus comparable regional models (Jais 2, ALLaM) that do publish this. Treat as one candidate for a controlled pilot (§3.4 below), not a default swap-in, given this platform's own content-quality standards would otherwise be applied inconsistently to its own model choice.

---

## PART 3 — PROPOSED ARCHITECTURE (extends existing systems; nothing here proposes deleting working code)

### 3.1 Generation pipeline — from 1 call to a real staged pipeline
Extend `enhanced_course_generator.py` (do not replace) into discrete, independently-callable stages, each writing its own record to a **new** `GenerationStageResult` model (stage name, input, output, pass/fail, score, timestamp) linked to the existing `GenerationAudit`:

1. **Source Retrieval** (already exists as `knowledge_service.get_sources_for_topic` — keep, extend to rank by the new Source Authority tiers below)
2. **Terminology Resolution** (NEW — query the Terminology Engine for every domain-relevant term before generation, inject resolved bilingual forms into the prompt)
3. **Learning Objective Definition** (extract as its OWN LLM call or deterministic step, output validated against Bloom's-taxonomy-style verbs, BEFORE content generation — not just a metadata field filled in alongside content)
4. **Content Generation** (existing call, but now receives a structured brief from steps 1-3 instead of a single mega-prompt)
5. **Domain/Technical Validation** (NEW — domain-specific rule checks per Source Authority map, §3.2)
6. **Educational Validation** (extend `quality_assurance_service.py`'s existing structural checks)
7. **Arabic Quality Gate** (NEW, see §3.3 — promote `audit_arabic_quality.py`'s logic from a manual script into an automatic gate)
8. **Consistency/Parity Check** (NEW, see §3.5)
9. **Quality Score & Threshold Gate** (extend existing scoring; make `log_generation()` actually pass a real computed score so `GenerationAudit.status` reflects reality instead of always defaulting to "pending")
10. **Publish** (existing)

**Migration approach:** this is additive — wrap the existing single-call generator as "stage 4" of the new pipeline rather than rewriting it. Stages 1, 6, 9-10 already have real (if incomplete) implementations to extend; 2, 3, 5, 7, 8 are genuinely new.

### 3.2 Terminology Engine — extend `TranslationGlossary`, don't replace it
Add fields to the existing model (additive migration): `term_alternates_ar` (JSON list), `abbreviation_en`, `abbreviation_ar`, `definition`, `domain` (FK to existing `Domain` model), `authority_level` (Tier 1-4, shared enum with §3.3's source tiers), `confidence` (float), `version`, `last_reviewed`. Add a `render_mode` field (`arabic_only` / `bilingual_parenthetical` / `english_technical` / `transliteration`) and build the actual decision logic the directive demands (currently only exists as an unimplemented suggestion in `TRANSLATION_ACTION_PLAN.md`). Seed initial entries from the UNESCO Thesaurus (§2.1) via its real SPARQL/REST access, respecting CC BY-SA 3.0 IGO attribution.

### 3.3 Source Authority tiers — extend `KnowledgeSource`/`QualityStandard`
Add a `authority_tier` field (1-4, per the directive's definition) to `KnowledgeSource`, additive to the existing flat `credibility` int (keep both — tier is categorical, credibility remains a fine-grained score within a tier). Extend `QualityStandard` (already domain-aware) with `required_minimum_tier` and `disallowed_tiers` per domain, enforced at the new Domain/Technical Validation pipeline stage (§3.1 step 5).

### 3.4 Arabic Quality Gate — promote the existing script into a real gate, add real model orchestration
Take `backend/audit_arabic_quality.py`'s existing heuristics (length thresholds, machine-translation-indicator blocklist) as the starting point — it's a real foundation, not throwaway. Extend it into pipeline stage 7 with: grammar/syntax checking (evaluate CAMeL Tools' morphological analysis for this, per §2.2, respecting its per-component license), terminology-consistency checking against the new Terminology Engine, and a genuine naturalness/fluency score. **Pilot Karnak-40B specifically as an Arabic-fluency reviewer model** (per the directive's Multi-Model QA pattern, §21) — Model A generates, Karnak reviews/critiques Arabic fluency specifically — rather than as a full generation replacement, given its own transparency gap noted in §2.4. Run this pilot on a small batch of real course content and compare against current output before any broader adoption decision.

### 3.5 EN↔AR Parity Checker — new, small, high-value component
A new service that, for any Course/Card with both English and Arabic content, checks: same count of `learning_outcomes`/`learning_outcomes_ar`, same card count and card-type distribution, presence of all cross-referenced terms in both languages per the Terminology Engine, and flags drift for human review rather than auto-blocking. Wire into pipeline stage 8.

### 3.6 Knowledge Graph — new `Concept` model, additive to existing `CourseRelationship`
Do not replace `CourseRelationship` (it works, keep it for its current pairwise use). Add a new `Concept` model (domain, name_en, name_ar, description, terminology FK) and a `ConceptRelationship` model (concept→concept edges: prerequisite/related/part-of) plus a `CourseConceptMap` linking table (course/lesson → concepts covered). This is additive infrastructure that existing recommendation/search features can adopt incrementally — it does not require migrating `CourseRelationship`'s existing data.

### 3.7 Native Arabic generation (directly addressing the directive's core demand, §1.7 above)
Change `enhanced_course_generator.py`'s prompt template: stop instructing the model to produce `title_ar` as "an accurate translation of title" — instead, provide the SAME source knowledge/evidence bundle to both language generations and instruct the model to **independently compose** the Arabic version for natural MSA educational writing, permitting restructured examples/sentence order where that serves Arabic comprehension better, while requiring both versions to cover the same underlying learning objectives (checked by §3.5's parity checker, not by requiring identical structure). This is a prompt-engineering and pipeline-ordering change, not an infrastructure rewrite — genuinely achievable without breaking the existing single-call mechanism, by changing what the model is told to do with the Arabic field.

### 3.8 MSA vs. Egyptian dialect — explicit, deliberate policy
Add a `register` parameter (`msa` / `egyptian_colloquial`) to every AI-service call that generates user-facing Arabic text. Hardcode `msa` for: course/lesson content, assessments, certificates, formal references (directive §9's explicit list). Hardcode `egyptian_colloquial` (or make it configurable) for: AI coach conversational replies, onboarding, hints, informal nudges — pilot using ArzEn (§2.2) as a light fine-tuning/few-shot reference set for tone, not a wholesale dialect-generation model swap.

---

## PART 4 — IMPLEMENTATION ORDER, DEPENDENCIES, AND ACCEPTANCE CRITERIA

| Phase | Item | Depends on | Acceptance criteria |
|---|---|---|---|
| 1 | Extend `TranslationGlossary` schema (§3.2) | none | New fields migrate cleanly; existing glossary entries unaffected |
| 1 | Add `authority_tier` to `KnowledgeSource` (§3.3) | none | Existing `credibility` scores untouched; new field defaults sensibly for existing rows |
| 1 | Fix `log_generation()` to pass a real quality_score (§1.1's dead loop) | none | `GenerationAudit.status` reflects actual computed quality, verified on 5 real generations |
| 2 | Native Arabic prompt rewrite (§3.7) | Phase 1 terminology fields (for consistent term injection) | A/B comparison on 5 real courses: new Arabic output judged by a human Arabic speaker as more natural than current output, without losing technical accuracy |
| 2 | MSA/dialect register parameter (§3.8) | none | Coach responses in "informal" contexts verifiably differ in register from course-content generation for the same underlying model |
| 3 | EN↔AR Parity Checker (§3.5) | Phase 1 fields | Correctly flags a manually-introduced drift (e.g. remove one learning outcome from Arabic only) in a test case |
| 3 | Promote `audit_arabic_quality.py` into an automatic gate (§3.4) | none (can run in parallel with Phase 2) | Running the existing script's logic automatically on save, with a real block/flag on failure, verified against both a known-clean and a known-scaffolded sample |
| 4 | Karnak-40B pilot as Arabic-fluency reviewer (§3.4) | Phase 3's gate infrastructure | Side-by-side comparison document: Karnak-reviewed vs. current-pipeline output on 10 real cards, human-judged |
| 4 | UNESCO Thesaurus integration for Terminology Engine seeding (§3.2, §2.1) | Phase 1 schema | At least 200 real bilingual terms populated with correct CC BY-SA 3.0 IGO attribution recorded |
| 5 | Concept/Knowledge Graph models (§3.6) | none (independent) | New models migrate cleanly; at least one existing feature (e.g. recommendations) demonstrates reading from the new graph without breaking its current `CourseRelationship`-based behavior |
| 5 | Full staged pipeline wrapper (§3.1) | Phases 1-4 (needs the gates to wrap) | A real course generation run produces a `GenerationStageResult` row for every one of the 10 stages, with at least stages 2, 3, 5, 7, 8 being genuinely new checks (not just relabeled existing steps) |

**Testing strategy:** every new gate/checker needs a test with a deliberately-broken input (matching the pattern already established this session for the scaffolding validator: a test that fails before the fix and passes after). **Versioning strategy:** all Terminology/Source-tier/Concept changes go through Django migrations, never manual DB edits. **Security:** no new external API calls (UNESCO SPARQL, any model endpoint) should embed credentials in code — use the existing env-var pattern already established in `ai_service.py`.

---

## PART 5 — WHAT THIS DOCUMENT DELIBERATELY DOES NOT DO

Per the directive's explicit instruction, this document does not propose deleting or replacing: `enhanced_course_generator.py`, `translation/engine.py`, `TranslationGlossary`, `QualityStandard`, `KnowledgeSource`, `CourseRelationship`, `GenerationAudit`, or the existing `AdminKnowledge.tsx` review queue. Every proposal above is additive (new fields, new models, new pipeline stages wrapping existing calls) or a targeted prompt/logic change to existing functions. Nothing requires a data migration that discards existing content or history.

---

*This document should be reviewed before any implementation begins, per the directive's explicit requirement. Once reviewed, work should proceed in the phase order above — each phase's acceptance criteria should be independently verified (live test, not just code review) before moving to the next, consistent with this session's established standard of practice.*
