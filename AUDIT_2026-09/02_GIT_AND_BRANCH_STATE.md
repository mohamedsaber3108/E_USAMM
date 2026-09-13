# 02 — Git & Branch State

## Canonical branch: `main`

`main` (= `origin/main` = `origin/HEAD`) is the newest, most complete branch. Every other branch is far behind it.

## Branch comparison vs `origin/main`

| Branch | Behind main | Ahead of main | Verdict |
|--------|-------------|---------------|---------|
| `origin/develop` | 398 | 0 | Stale — fully superseded by main |
| `origin/feature/dark-mode-ai-coach-fixes` | 376 | 0 | Stale — already merged/superseded |
| `origin/mvp-ready-v1` | 396 | 0 | Stale snapshot |
| `origin/production-ready` | 373 | 1 | 1 commit: `4249ccf` guard silk URLs behind DEBUG — already effectively in main's settings |
| `origin/setup/local-development` | 398 | 1 | 1 commit: `c2193d4` seed scripts — old |
| `origin/fix/phase-0-critical-fixes` | 76 | 2 | 2 commits: a plan doc + "implementation file with ready-to-execute code" (planning artifacts, not merged code) |

**Conclusion:** There is **no meaningful unmerged work**. `main` is ahead of all branches. The "ahead" commits on the 3 branches are either already reflected in main's current state (silk guard) or are planning documents, not production code. You do **not** need to merge anything.

Recommended cleanup (optional): delete the stale remote branches after confirming, to remove confusion:
`develop`, `feature/dark-mode-ai-coach-fixes`, `mvp-ready-v1`, `setup/local-development`. Keep `production-ready` only if it's your deploy target.

## Current working-tree state (uncommitted)

The working tree has **this session's Arabic-engine + audit work uncommitted**. Modified/new files:

**New (untracked):**
- `backend/api/core/engines/arabic_engine.py` — unified Arabic engine
- `backend/api/translation/management/commands/arabic_engine.py` — backfill/status/quality command
- `backend/api/courses/migrations/0108_course_instructor_bio_ar_course_prerequisites_ar.py`
- `backend/api/notifications/migrations/0002_notification_arabic_fields.py`
- `backend/api/onboarding/migrations/0006_onboardingstep_tags_jsonfield.py`
- `backend/api/sandbox/apps.py`, `backend/api/sandbox/views.py` (moved out of `__init__.py`)
- `backend/api/marketing/serializers.py`
- `backend/services/course_generator.py` (relocated from `api/ai/`)

**Modified:** `ai_coach/views.py`, `core/engines/content.py`, `core/engines/setup.py`, `courses/models.py`, `gamification/serializers.py`, `notifications/{models,serializers}.py`, `onboarding/models.py`, `sandbox/{__init__,urls}.py`, `simulations/serializers.py`, `translation/{engine,signals}.py`, `users/serializers.py`, `config/settings/{base,dev}.py`, `services/arabic_quality_gate.py`, `frontend/src/{App.tsx,i18n/index.ts}`, `frontend/tailwind.config.ts`, `docker-compose.yml`, and more.

**Deleted:** `backend/api/ai/course_generator.py` (moved to services), `backend/config/settings.py` (stub, merged into base), `frontend/src/pages/Pricing.old.tsx` (dead).

### Recommendation
Commit this session's work as a single coherent commit on a new branch (e.g. `feature/arabic-engine-and-hardening`) so it's reviewable, then PR into `main`. Do **not** commit directly to `main`.

> ⚠️ Before committing: `.env` files were sanitized this session (placeholders), but the **real AWS key is still in git history** (`155cd78`). Rotate the IAM key and scrub history with `git filter-repo` — see `06_CONFLICTS_AND_BUGS.md`.
