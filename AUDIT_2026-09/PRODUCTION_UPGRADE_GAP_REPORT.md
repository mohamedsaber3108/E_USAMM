# Production Upgrade Gap Report — eusam-backend

> READ-ONLY audit. No production writes, migrations, restarts, or DB changes were
> performed. No secret values were printed or recorded. Scope: `eusam-backend`
> and its own database (`eusam_db`) only.

Audit date: 2026-10-14
Production HEAD: `a825b087`
Target HEAD: `c288df0` (origin/main)
Verdict (see §9): **SAFE WITH RECONCILIATION**

---

## 1. Environment (verified on server, read-only)

| Item | Value |
|------|-------|
| Host | `ip-172-31-34-239` (Ubuntu 24.04, shared multi-tenant) |
| App dir | `/home/ubuntu/.openclaw/workspace-architect/E-USAM` |
| Service | `eusam-backend.service` → `.venv/bin/python -m gunicorn config.wsgi:application --bind 127.0.0.1:8002 --workers 3` |
| Settings | `config.settings.production` |
| Python | 3.12.3 (target requires `>=3.12` ✅) |
| uv | 0.11.24 |
| DB engine | PostgreSQL (`postgresql@16-main`) |
| DB name | **`eusam_db`** (NOT `eusam_production`; that compose default is unused) |
| DB host/port/user | `localhost` / `5432` / `eusam_user` |
| Redis | running `127.0.0.1:6379` |
| Nginx | serves `edu.usamif.com`, proxies `/api/` → `127.0.0.1:8002` |

⚠️ **Shared host**: also runs `ecareer`, `flowly`, `teamx`, `shv`, `zahra_erp`,
`usam.service` (separate "USAM Marketplace", crash-looping — NOT ours). All
actions must stay scoped to `eusam-backend` + `eusam_db`.

## 2. Git divergence (authoritative, computed from local clone)

- **merge-base(`a825b087`, `c288df0`) = `a825b087`** → target is a **direct
  descendant**; this is a clean **fast-forward** (no divergent git history).
- Production is **0 ahead, 13 behind** target.
- **13 commits**, **67 files** changed.
- **Dependencies: NO change** (`pyproject.toml` identical) → no new Python
  packages required. `uv.lock` has a trivial 1-line working-tree drift on prod
  (cosmetic; note only).

### 13 commits
```
31516e6 ecosystem (Explore/deep links/safe-redirect)
20e80e8 Phase0 money layer + currency settings
04c776f legal backend (api.legal)
6254241 legal frontend (Legal/Cookie/Privacy)
73c88bd payments hardening (idempotency/webhook replay/ledger/currency)
13b086c refund lifecycle
a66540a reconciliation + minimal subscriptions
b339aa1 finance RBAC + Admin Finance
0c82fd9 Bank of Alexandria scaffold
f27a783 currency on pricing surfaces + policy publication
62857a6 audit docs + ownership tests
9a3c14e payments: no silent provider fallback
c288df0 production deploy runbook
```

## 3. App / settings changes

- **INSTALLED_APPS: only `api.legal` is NEW.** `api.payments` is already
  installed on production.
- New settings in `base.py`: `PLATFORM_CODE` (default `E`),
  `PLATFORM_BASE_CURRENCY` (EGP), `PLATFORM_ENABLED_CURRENCIES`, and four
  `BANK_OF_ALEXANDRIA_*` env keys (all default empty → BoA stays disabled).
- `config/urls.py` adds `/api/v1/health/` and others (already present at target).

## 4. Migrations added (target, not yet on prod DB)

| App | Migrations to apply | Risk |
|-----|---------------------|------|
| `legal` | `0001, 0002(seed), 0003, 0004` | **Low** — app absent on prod, clean install; `0002` seeds draft policy placeholders, `0003` unpublishes them, `0004` widens a column |
| `payments` | `0002(money cols), 0003(backfill DATA), 0004(refund), 0005(plan/reconciliation/subscription), 0006(financepermission)` | **Low** — see §5 |
| `users` | **(none in target)** | ⚠️ **RECONCILIATION REQUIRED** — see §6 |

## 5. Data-risk assessment (verified against live DB)

- `payments_order` row count = **0**; paid orders = **0**.
  → `payments/0003_backfill_order_money_and_ledger` (a `RunPython` data
  migration) has **nothing to process** — zero rows touched, zero risk. Its
  reverse is a no-op; it is idempotent regardless.
- `legal` tables: **absent** → clean create, no conflict.
- Only `payments_order` + `payments_transaction` tables exist today; all other
  payments tables (refund, ledger, plan, subscription, reconciliation,
  financepermission) will be created fresh.

**Conclusion:** payments + legal portion is additive and low-risk on this DB.

## 6. The `users` migration-history defect (the real blocker)

### Production DB `django_migrations` (users) — 11 rows
```
0001_initial
0002_alter_user_email_...
0003_useraddress
0004_userprofile                          ← NO FILE (replaced/dead history)
0005_userprofile_is_first_login_and_more  ← NO FILE (replaced/dead history)
0004_add_masar_personalization_fields
0006_merge_20260720_0545                   ← NO FILE (replaced/dead history)
0005_userprofile_has_seen_tour             ← file exists on PROD only (untracked)
0006_remove_userprofile_has_seen_tour      ← file in repo + prod
0007_merge_20260819_2339                   ← file exists on PROD only (untracked)
```

### Key facts (read-only verified)
- The current prod graph **loads cleanly** (`showmigrations users` succeeded, no
  `InconsistentMigrationHistory`). The 3 fileless rows are harmless
  **replaced/dead ancestors** — leave them (never delete history).
- Prod disk has `0005_userprofile_has_seen_tour` + `0007_merge_20260819_2339`
  as **untracked** files. The **target repo `c288df0` does NOT contain them.**
- `has_seen_tour` column: **does not exist in the DB** (net of add→remove).
- `makemigrations --check` on prod wants a new `0008_remove_userprofile_has_seen_tour`
  → migration *state* still thinks the field exists, but the model doesn't.

### Why this blocks a naive deploy
If `c288df0` is deployed as-is, the deployed `users/migrations/` folder will be
**missing `0005_userprofile_has_seen_tour` and `0007_merge_20260819_2339`**,
which the production DB records as **applied**. Running `migrate` would raise
**`InconsistentMigrationHistory`** (DB references migrations with no files).

**This is a repository defect**, not a server defect: the repo is missing two
legitimate migrations that production already applied. It must be fixed in the
repo **before** deployment. See `MIGRATION_RECONCILIATION_PLAN.md`.

## 7. Production-only files — classification (no deletion/move performed)

| File | Classification | Disposition |
|------|----------------|-------------|
| `api/users/migrations/0005_userprofile_has_seen_tour.py` | **Legitimate, applied in DB, missing from repo** | Bring into repo (reconciliation) |
| `api/users/migrations/0007_merge_20260819_2339.py` | **Legitimate merge, applied in DB, missing from repo** | Bring into repo (reconciliation) |
| `backend/uv.lock` (modified) | Trivial 1-line drift | Cosmetic; note only |
| `backend/apply_phase0_fixes.sh` | **Scaffolding/instruction script** (mkdir + prints + `makemigrations`); origin of the ad-hoc `users` migration drift. Did not hand-alter schema. | Leave; do not run |
| `api/onboarding/path_generator.py.backup` | Stale `.backup` artifact | Leave (clean later) |
| `api/users/urls.py.backup` | Stale `.backup` artifact | Leave (clean later) |
| `backend/package-lock.json` | Stray (backend is Python) | Leave (clean later) |
| `frontend/0` | Stray artifact (likely `> 0` redirect typo) | Leave (clean later) |

## 8. Runtime gap

- Python 3.12.3 satisfies target `requires-python >=3.12`. ✅
- No dependency changes (`pyproject.toml` identical). ✅ (re-sync `uv` anyway on
  deploy for safety; expected no-op.)
- systemd ExecStart + Gunicorn config unchanged by this upgrade.
- Static: WhiteNoise → `collectstatic` required on deploy.
- Frontend: `npm ci && npm run build` → `dist/` → publish to Nginx root.
- **No runtime blockers.**

## 9. Verdict

**SAFE WITH RECONCILIATION.**

- Git: clean fast-forward. ✅
- Data: payments empty (0 orders), legal clean install, backfill no-ops. ✅
- Runtime/deps: no change, Python OK. ✅
- **Blocker:** `users` migration-history defect — the repo lacks two migrations
  (`0005_userprofile_has_seen_tour`, `0007_merge_20260819_2339`) that production
  has applied; deploying as-is → `InconsistentMigrationHistory`. Must reconcile
  in the repo first (see `MIGRATION_RECONCILIATION_PLAN.md`).

No deployment, migration, restart, or DB change has been performed.
