# E-USAM readiness report

Base: `main` at `9a69a5c`. Written from files read in the repo on 2026-11-26. Nothing here was run against a live server. Docs-only change.

## Stack

| Part | What | Where |
|---|---|---|
| Backend | Django 5.2, DRF 3.16, Python 3.12 | `backend/` |
| Frontend | React 18, Vite 5, TypeScript, Tailwind, shadcn | `frontend/` |
| Database | PostgreSQL (CI and prod). SQLite is the fallback when `POSTGRES_DB` is not set | `backend/config/` |
| Jobs / cache | Redis (`REDIS_URL`) | `docker-compose.yml` |
| Container | `backend/Dockerfile` (python:3.12-slim, `uv sync --no-dev`) | `backend/` |
| CI | one workflow, `.github/workflows/ci.yml` | no lint, scan, build or deploy step |

## Where dependencies live

- Backend: `backend/pyproject.toml` and `backend/uv.lock`. These are the real list.
- `backend/requirements.txt` holds only `openpyxl`. Do not install from it alone.
- Frontend: `frontend/package.json` (npm).

## Run

Backend (replace `<VENV>` with your own virtualenv outside the repo):

1. `cd backend`
2. Install dependencies with `uv sync` (or create `<VENV>` and install from `pyproject.toml`).
3. Copy `backend/.env.example` to `backend/.env` and set values (see names below).
4. `python manage.py migrate`
5. `python manage.py runserver`

Frontend:

1. `npm --prefix frontend ci`
2. `npm --prefix frontend run dev`

## Test

Backend, with test-only values (not secrets):

`env SECRET_KEY=local-test-only-not-secret DJANGO_SETTINGS_MODULE=config.settings DEBUG=True <VENV>/bin/python backend/manage.py check`

`env SECRET_KEY=local-test-only-not-secret DJANGO_SETTINGS_MODULE=config.settings DEBUG=True <VENV>/bin/python backend/manage.py test api.payments --noinput`

Frontend: `npm --prefix frontend test` (vitest).

Known from the earlier test run on this host: `manage.py check` showed no issues, and the payments tests passed (70 tests). SQLite was used, so tests that need Postgres-only features may differ. Tests that need Postgres, Redis, Docker or a browser were not run. 17 of 20 Django apps have no test file.

## Deploy

Follow `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`. Other helper files: `deploy/nginx-eusam.conf`, `deploy/seed_all_production.sh`, `scripts/verify_production.sh`, `eusam-backend.service`. Deploy needs owner approval.

## Environment variable names

From `backend/.env.example` (names only):

`SECRET_KEY`, `DJANGO_SETTINGS_MODULE`, `ENVIRONMENT`, `ALLOWED_HOSTS`, `GMAIL_CLIENT_SECRETS_FILE`, `GMAIL_SENDER_EMAIL`, `DEFAULT_FROM_EMAIL`, `FRONTEND_URL`, `REDIS_URL`, `PAYMENTS_DEFAULT_PROVIDER`, `BANK_OF_ALEXANDRIA_MERCHANT_ID`, `BANK_OF_ALEXANDRIA_API_KEY`, `BANK_OF_ALEXANDRIA_WEBHOOK_SECRET`, `BANK_OF_ALEXANDRIA_BASE_URL`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `PAYMOB_API_KEY`, `PAYMOB_INTEGRATION_ID`, `PAYMOB_HMAC_SECRET`, `FAWRY_MERCHANT_CODE`, `FAWRY_SECURITY_KEY`.

Other names (for example `POSTGRES_DB`, `DEBUG`) are read by the settings code but are not in the example file.

## Remote branches (26, excluding `origin/HEAD`)

Checked with `git branch -r --merged origin/main` and `--no-merged`. "Merged" means the branch tip is an ancestor of `main`.

| Branch | Merged into main? | Note |
|---|---|---|
| main | n/a | truth branch |
| develop | yes | |
| docs/legal-privacy-master-audit | yes | |
| feat/course-pricing-egp-tiers | yes | |
| feat/legal-privacy-completion | yes | |
| feat/platform-egp-fx-payment-completion | yes | |
| feat/pricing-usd-surcharge-ceiling | yes | |
| feat/production-finalization-neutral-ux | yes | |
| feature/arabic-engine-and-hardening | yes | |
| feature/dark-mode-ai-coach-fixes | yes | |
| fix/legal-footer-unpublished-ux | yes | |
| fix/users-migration-reconciliation | yes | |
| implementation/phase-0-start | yes | |
| local/setup/local-development | yes | |
| mvp-ready-v1 | yes | |
| worktree-agent-a74669636267cfd47 | yes | |
| archive/reflog-pc-2026-11-24 | no | archive, keep |
| archive/untracked-docs-2026-11-24 | no | archive, keep |
| eusam/fix-sandbox-staff-only | no | open PR work |
| feat/masar-no-auto-enrol | no | fix for AI auto-enrol, not merged yet |
| fix/phase-0-critical-fixes | no | open |
| local/docs/legal-privacy-master-audit | no | open |
| local/server-agentai/fix-phase-0-critical-fixes | no | server copy |
| local/server-agentai/stash-mvp-ready-v1 | no | server stash, archive |
| production-ready | no | owner must say which branch is the deploy source |
| setup/local-development | no | open |

Proposal only: merged branches could be removed later. Nothing is deleted by this PR.

## Loose files (proposal only, no deletion)

| Path | What it looks like | Proposal |
|---|---|---|
| `migration_backups/20260722_031520` | old migration backup folder | move to an archive branch or storage after owner check |
| `migrations.tar.gz` | archive of migrations (not unpacked) | same |
| `backend/AUDIT_DETAILED_RESULTS.json`, `backend/CONTENT_AUDIT_RESULTS.json` | audit output | move to `docs/audits/` |
| `backend/AUDIT_EXECUTIVE_SUMMARY.md`, `backend/CONTENT_QUALITY_AUDIT.md`, `backend/ENRICHMENT_LOG.md`, `backend/MODEL_QA_AUDIT_2026-08.md`, `backend/TRANSLATION_ACTION_PLAN.md` | reports | move to `docs/` |
| `backend/translation_log.txt` | log file | stop tracking, add to `.gitignore` |
| `backend/analyze_specialization_coherence.py`, `analyze_user_demand.py` | one-off analysis | move to `backend/scripts/` |
| `backend/audit_arabic_quality.py`, `audit_course_content.py`, `audit_course_quality_deep.py`, `audit_random_simulations.py`, `audit_simulation_coverage.py`, `generate_quality_audit.py` | one-off audit scripts | move to `backend/scripts/audits/` |
| `backend/check_bedrock_models.py` | check script | move to `backend/scripts/` |
| `backend/create_business_marketing_ai.py`, `create_missing_domains.py`, `create_priority_simulations.py`, `create_remaining_simulations.py`, `create_simulation_tables.py`, `create_uxui_profile.py`, `enhance_ai_configs.py`, `fix_simulation_phases.py`, `link_missing_ai_configs.py`, `load_all_batches.py`, `seed_simulation_data.py`, `seed_all_professions.sh` | seed and data-fix scripts | move to `backend/scripts/seed/`, then make them management commands if still used |
| `backend/test_simulation_api.py` | test at backend root | move into an app's tests |
| `backend/sitemaps.py` | app code at root | keep, check if used |
| `docs/*.sh`, `docs/*.py` | scripts inside docs | move to `scripts/` |
| `docs/` (about 130 status and plan files) | many old status reports | keep `USAM_PRODUCTION_DEPLOY_RUNBOOK.md`, archive the rest |
| `start-dev.bat` | Windows helper | keep |

Any move needs a check that nothing imports or calls the file first. Not checked here.

## Not checked

- Whether the listed scripts are still used or imported.
- Contents of `migrations.tar.gz` and `migration_backups/`.
- Live servers.
- Secret scan: see `docs/SECRET_SCAN.md`.
