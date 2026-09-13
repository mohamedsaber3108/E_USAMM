# 07 — Unified Arabic Engine Status

Built and verified this session. This is the "engine, not part-by-part" system you asked for.

## What it is

`backend/api/core/engines/arabic_engine.py` — a single `ArabicEngine` orchestrator registered alongside the other platform engines (`engines/setup.py`). It is the one authoritative entry point for all Arabic/bilingual operations.

### Public API
```python
from api.core.engines.arabic_engine import arabic_engine

arabic_engine.translate(obj)             # sync — full pipeline for one object
arabic_engine.translate_async(obj)       # queue via RQ (used by signals)
arabic_engine.quality_check(obj)         # run Arabic quality gate only
arabic_engine.backfill(ModelClass)       # bulk-translate all missing Arabic
```

### Pipeline per object
1. Detect content type → dispatch to correct translator (Course = full pipeline incl. cards/modules/lessons; everything else = single batched AI call).
2. Translate all `_ar` fields (from `FIELD_MAPS`, 15+ content types).
3. Run `ArabicQualityGate` (scaffolding block, MT-indicator warn, length, terminology consistency, optional G-Eval fluency).
4. Persist a `TranslationJob`; flag it for review if the gate fails.
5. Emit `arabic.translated` on the EventBus.

### Dialect policy (enforced)
- **MSA (فصحى):** course/lesson/assessment/certificate/curriculum content.
- **Egyptian colloquial:** AI coach responses, nudges (wired into `ai_coach/views.py` via `dialect_policy.get_register_instruction`).

## Management command

`python manage.py arabic_engine <action>`:
- `status` — coverage report across all supported models (verified working).
- `backfill --model courses.Course` / `--all` — bulk translate; supports `--dry-run`, `--batch-size`.
- `quality --model courses.Course --id 42` — run the gate on one object.

## Auto-translation signals (wired)
`translation/signals.py` now auto-queues translation on save for: **Course** (on publish), **SimulationTemplate** (on activate), **CourseBundle**, **CareerGoal**, **Badge** — all through `arabic_engine.translate_async`.

## Serializers now language-aware
`LocalizedSerializerMixin` applied to gamification, simulations, notifications serializers → API returns `title`/`description` in the request's language (`?lang=ar` or `Accept-Language`), no raw `_ar` leakage. Courses/careers already had the `localized()` helper.

## Model coverage (fields now exist)
`_ar` fields present on: Course (incl. new `prerequisites_ar`, `instructor_bio_ar`, `meta_description_ar`), Card, CourseModule, Lesson, Domain, CourseCategory, CourseBundle; Badge, Challenge, GlobalChallenge; CareerGoal, Roadmap, RoadmapStage, RoadmapMilestone; KnowledgeSource, SourceCollection, Concept, SourceTag; Bundle, BundleFeature; LearningPath, OnboardingStep; **Notification (new: title_ar, body_ar, action_text_ar)**; SimulationTemplate/Phase/Task, CareerJourney, DomainSpecialization.

## Frontend Arabic
- `ar.json` ≈ parity with `en.json`; RTL handled centrally (`i18n/index.ts`); `fallbackLng` fixed to `en`; Arabic fonts (Cairo, IBM Plex Sans Arabic) loaded and added to Tailwind (`font-arabic`).
- Remaining gap: Regime-B pages hardcode `left/right` — sweep to logical properties.

## ⚠️ What's left for Arabic to be "complete"
1. **Populate content** — run `arabic_engine backfill --all` with real AWS Bedrock creds (current coverage = 0%).
2. **Human review** — the quality gate flags; a human reviewer should approve flagged `TranslationJob`s before AR content goes live.
3. **RTL sweep** on the Regime-B frontend pages (see `04_FRONTEND_AUDIT.md`).
4. **Verify the RQ worker + scheduler** are running so async translation jobs actually process.

## Verification done this session
- `manage.py check` ✅ · `makemigrations --check` (no drift) ✅ · `migrate` ✅ · `arabic_engine status` ✅ (lists all 17 content types with live counts).
