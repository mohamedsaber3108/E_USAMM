# Production Release — 2026-10-18

E-USAM (`edu.usamif.com`). Release of PR #4 + PR #5 + PR #6 (and the full
pre-frozen commerce/legal commit series) to production.

Procedure followed: INSPECT → RECONCILE → BACKUP → VERIFY → DEPLOY → MIGRATE →
BUILD → RESTART → SMOKE TEST → VERIFY. No step skipped; each verified against
real command output on the production host.

---

## 1. Previous production SHA
`a825b087004c069cb61f4fecaf05cb9a6fbe7536` (branch `main`) — the frozen baseline.

## 2. New production SHA
`fb97b14c55f23c815c8a2adfc09dcc3650e2fa86` (fast-forward, `--ff-only`, verified
`AFTER == TARGET`). HEAD = "Merge pull request #6".

## 3. New origin/main SHA
`fb97b14c55f23c815c8a2adfc09dcc3650e2fa86` (host `origin/main` after deploy-key
auth was fixed and `git fetch` succeeded: `a825b08..fb97b14`).

## 4. Every deployed commit (20 commits, a825b08..fb97b14)
- `fb97b14` Merge PR #6 (platform EGP/FX/payment-ready checkout)
- `fe30345` Merge PR #5 (legal/privacy completion)
- `036a8fd` feat(platform): EGP canonical base + display-only FX + honest checkout
- `5c0b0d9` feat(legal): legal/privacy/consent pass
- `f327fa2` Merge PR #4 (users migration reconciliation + CI Py3.12)
- `c200203` ci: backend on Python 3.12
- `ca9c9a6` fix(users): reconcile migration graph (0005/0007_merge + safe 0008)
- `c288df0` docs(deploy): production deploy runbook
- `9a3c14e` fix(payments): no silent provider fallback; unknown provider fails safe
- `62857a6` docs+chore(live-readiness): tracker inventory, ownership tests, checklists
- `f27a783` fix(live-readiness): centralized currency on pricing + policy publication state
- `0c82fd9` feat(commerce): Phase 7+8 — Bank of Alexandria adapter scaffold + report
- `b339aa1` feat(commerce): Phase 6 — financial RBAC + Admin Finance Center + analytics
- `a66540a` feat(commerce): Phase 5 — reconciliation + minimal subscriptions
- `13b086c` feat(commerce): Phase 4 — refund lifecycle
- `73c88bd` feat(commerce): Phase 3 — payments hardening (idempotency, webhook replay, ledger)
- `6254241` feat(legal): Phase 2 — Legal Center, Cookie CMS, Privacy Center (frontend)
- `04c776f` feat(legal): Phase 1 — api.legal backend
- `20e80e8` feat(commerce): Phase 0 — Money layer + platform/currency settings
- `31516e6` feat(ecosystem): USAM Master integration

84 files changed, +10,181 / −59.

## 5. Relevant commits found outside main and their disposition
Audited all branches at release time. Nothing outside `main` needed to ship:
- `feat/platform-egp-fx-payment-completion` (036a8fd) — MERGED (PR #6, now in main).
- `fix/users-migration-reconciliation` (c200203) — SUPERSEDED (in main via PR #4).
- `fix/phase-0-critical-fixes` (c947676) — DOCUMENTATION ONLY (4,888 lines of `.md`).
- `production-ready` (4249ccf) — REQUIRES REVIEW (stale, 2026-07-14, single silk-guard commit).
- `setup/local-development` (c2193d4) — EXPERIMENTAL/SUPERSEDED (40k-line divergence, 2026-06).
- `develop`, `feature/arabic-engine-and-hardening`, `feature/dark-mode-ai-coach-fixes`,
  `mvp-ready-v1` — SUPERSEDED/stale (0 commits ahead of main or long superseded).
No orphan/unmerged relevant commit was deployed. Everything released existed in `main`.

## 6. DB backup path + verification (hard gate — PASSED)
- Path: `~/eusam_db_backup_20261018_222311.dump` (PostgreSQL custom format, `eusam_db`).
- Size: 26,865,680 bytes (~26 MB); `chmod 600`.
- `pg_dump` exit 0; `pg_restore --list` exit 0; TOC count = **1229**.
- Auth via `~/.pgpass` (0600); no credentials printed at any point.
- An earlier 0-byte dump from a failed auth attempt was deleted (not a valid backup).

## 7. Migrations applied (`migrate` exit 0; all nodes [X])
- legal: `0001_initial`, `0002_seed_legal_baseline`, `0003_unpublish_seed_drafts`,
  `0004_alter_policyversion_status`, `0005_seed_remaining_policies_and_payment_security`
- payments: `0002_order_amount_minor…`, `0003_backfill_order_money_and_ledger`,
  `0004_refund`, `0005_plan_reconciliationrecord_subscription`,
  `0006_financepermission`, `0007_exchangerate`
- users: `0008_remove_userprofile_has_seen_tour`
Users reconciliation verified clean: prod already had `0005`/`0006`/`0007_merge`
applied; only `0008` was applied now. No `InconsistentMigrationHistory`, no `--fake`,
no history rewrite. Plan reviewed before apply; only expected nodes, nothing destructive.

## 8. Backend dependency result
`uv sync --frozen` exit 0 (lockfile-exact). Removed dev/test-only packages
(pytest, coverage, pip, editable self-pkg) — correct for a production env; no runtime
impact. `manage.py check` exit 0 (1 silenced; only the pre-existing benign
`django_ratelimit.W001` Redis-cache-not-officially-supported warning + known
`dj_rest_auth` deprecations). Python 3.12.3.

## 9. Frontend build result
`npm ci` (package-lock) + `npm run build` (Vite) → exit 0, `✓ built in 32.53s`,
`dist/index.html` produced. Published into live docroot `/var/www/eusam` via
`rsync -a --delete` (and re-confirmed via cp fallback):
`LIVE_INDEX_HASH == BUILT_INDEX_HASH` (`510e1ec23a2447a7e519fd9fa45981453d3d56fb`).
Previous docroot backed up: `~/eusam_www_backup_20261018_223457.tgz` (912K).
(First publish attempt failed on `/var/www` root ownership; corrected by writing
into the ubuntu-writable `/var/www/eusam` directly. No other vhost touched.)

## 10. Services restarted
`eusam-backend` only (`systemctl restart eusam-backend`) → `active (running)`,
3 Gunicorn workers on `127.0.0.1:8002`. Nginx: config unchanged, `nginx -t` OK,
no reload needed (static assets served directly). No unrelated service touched
(usam, ecareer, flowly, teamx, shv, zahra_erp left alone).

## 11. Backend health
`active (running)`, memory ~190 MB, no app errors/tracebacks/500s in the restart
window (only benign SIGTERM lines from the old workers shutting down).

## 12. Live URLs tested (`https://edu.usamif.com`)
Pages (HTTP 200): `/`, `/legal`, `/pricing`, `/courses`, `/checkout`.
API (HTTP 200, prefix is `/api/v1/`):
- `/api/v1/health/`
- `/api/v1/payments/fx/currencies/`
- `/api/v1/payments/fx/rates/`
- `/api/v1/payments/fx/convert/?base_amount_minor=10000&display_currency=USD`
- `/api/v1/payments/providers/`
- `/api/v1/legal/policies/current/`

## 13. Arabic (AR) results
NOT VERIFIED by this release process. AR RTL layout, translations, currency labels,
and checkout copy require visual browser confirmation (owner action). The i18n `ar.json`
bundle is built and deployed; rendering was not visually inspected from the host.

## 14. English (EN) results
Pages return 200 and the new build is live. Full EN visual/interaction verification
(LTR layout, flows) requires browser confirmation (owner action). Not claimed as
visually verified here.

## 15. EGP results (LIVE VERIFIED)
`fx/currencies` → `base_currency: EGP`, display `[EGP, USD, SAR, AED]`, with explicit
note that non-base is display-only and all payments settle in base. EGP is the
canonical base/settlement currency live.

## 16. FX results (LIVE VERIFIED)
- `fx/rates`: EGP = `source:base, available:true`; USD/SAR/AED =
  `source:fallback, rate:null, available:false` (no admin rates configured).
- `fx/convert` (base_amount_minor=10000, display_currency=USD) →
  `display_amount_minor:10000, display_currency:EGP, converted:false,
  is_display_only:true` — safe EGP fallback with amount preserved, no compounding,
  base never mutated. Correct param contract: `?base_amount_minor&display_currency`.
- Providers: `["manual"]` only — no live gateway, honest pending.

## 17. Checkout results
Backend-side: paid flow has no fake-success path; only backend-confirmed free access
succeeds; manual-only providers → honest pending; `/checkout` page serves 200.
Full click-through (paid→checkout route, free→enroll, acceptance gate, no silent paid
enroll) requires browser confirmation (owner action) — not visually verified here.

## 18. Legal / privacy results (LIVE VERIFIED for draft-safety)
`PolicyVersion`: 26 rows, all `draft`, `published_count = 0`.
`/api/v1/legal/policies/current/` → `{"policies":[]}` — no policy publicly published.
Draft policies did NOT auto-publish. Publishing remains an explicit owner action in admin.

## 19. Remaining external blockers (unchanged; honest)
- `REQUIRES FX PROVIDER CONFIGURATION` — external live FX provider not configured;
  manual/admin rates work now; safe EGP fallback until rates are added.
- `REQUIRES PAYMENT PROVIDER CONFIRMATION` — Bank of Alexandria; providers = manual only.
- `REQUIRES LEGAL REVIEW` — all policies are drafts; owner must review + publish.
- `REQUIRES BUSINESS CONFIGURATION` — refund windows, tax/VAT, retention.
- `REQUIRES SECURITY REVIEW` — PCI SAQ scope, finance RBAC.
- `PENDING OTHER PLATFORM REPOSITORY` — business/gov/career/freelancing/kids surfaces.

## 20. Rollback point
- Code: `git reset --hard a825b087004c069cb61f4fecaf05cb9a6fbe7536` (recorded in
  `~/eusam_rollback_sha.txt`).
- Database: restore `~/eusam_db_backup_20261018_222311.dump` (TOC 1229) via `pg_restore`.
- Frontend docroot: `~/eusam_www_backup_20261018_223457.tgz`.
- Preserved pre-existing production-local files: `~/eusam_preexisting_20261018_221921/`
  (2 users-migration files confirmed byte-identical to main; 5 stray artifacts — nothing deleted).

## 21. Overall result
**PARTIALLY VERIFIED.**

Server-side / API: **LIVE VERIFIED** — deploy at `fb97b14`, migrations applied clean,
EGP canonical base, FX display-only with safe EGP fallback, providers manual-only
(honest pending), ExchangeRate table present (0 rows), legal drafts unpublished,
no 500s/errors, frontend published and reachable (pages 200, live hash == build hash),
backend healthy.

NOT claimed: **NOT BROWSER VERIFIED, NOT STAGING VERIFIED, NOT (visually) LIVE
VERIFIED** for AR/EN rendering, RTL/LTR, visual currency labels, and interactive
checkout click-through. Those require human browser confirmation and are the only
remaining verification items. Production is functional end-to-end at the HTTP/API layer.
