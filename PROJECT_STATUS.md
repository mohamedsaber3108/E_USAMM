# E-USAM — Project Status & Handover

**Last updated:** 2026-10-20
**Repository:** `github.com/Mahmoud-Elwazeer/E-USAM`
**This document is the single source of truth for resuming work.** It records verified facts as of the commit below. Items are marked **DONE / PENDING / UNVERIFIED / BLOCKED** — do not treat PENDING or UNVERIFIED items as complete.

---

## 0. Snapshot (verified)

| Fact | Value |
|---|---|
| `origin/main` HEAD | `8a69256147c1c84651a0f4bb2397f178222bfce7` (Merge PR #9) |
| Latest feature commit in main | `da805fa65e1dc4e20f1356734117f63b81cd10f6` (finalization) |
| **Production (live `edu.usamif.com`) currently runs** | `fb97b14c55f23c815c8a2adfc09dcc3650e2fa86` |
| Production host | EC2 `the production host` (172.31.34.239), Ubuntu 24.04, repo at `/home/ubuntu/.openclaw/workspace-architect/E-USAM`, web root `/var/www/eusam`, backend `eusam-backend` gunicorn on `127.0.0.1:8002` |
| **Production is BEHIND main** | main has PR #7/#8/#9 (hotfix + docs + finalization) NOT yet deployed |

**Key gap:** `main` (`8a69256`) contains three merged changes that are **not yet on production** (`fb97b14`): the legal-footer hotfix (PR #7), the legal/privacy audit docs (PR #8), and the production-finalization neutral-UX change (PR #9). The finalization deploy was attempted but **halted at Step 1 (NO-GO)** — see §6.

---

## 1. Project overview & architecture

E-USAM is an AI-driven bilingual (EN/AR) learning platform.

- **Backend:** Django 5.2 / DRF, Python 3.12, Gunicorn. Code under `backend/api/<app>`. Apps: `admin_ai, ai_coach, ai_workspace, analytics, bundles, careers, core, courses, gamification, knowledge, legal, marketing, notifications, onboarding, payments, practice, sandbox, simulations, translation, users`. Prod settings module: `config.settings.production`. DB: PostgreSQL (`eusam_db` / `eusam_user` / localhost:5432). Redis used for cache/queue (optional locally).
- **Frontend:** React + Vite + TypeScript (`frontend/`). Build: `npm run build` (Vite) → `dist/`, published to `/var/www/eusam`. i18n via `frontend/src/i18n/{en,ar}.json`; RTL handled globally in `frontend/src/i18n/index.ts`.
- **API prefix:** `/api/v1/...` (NOT `/api/`). Nginx vhost `edu.usamif.com` serves static from `/var/www/eusam`; proxies `/api/`, `/admin/`, `/swagger/` to `127.0.0.1:8002`.
- **Money/commerce:** EGP is the canonical base/settlement currency (`backend/api/payments/money.py`). FX is **display-only** (`backend/api/payments/fx.py`, `ExchangeRate` model) with safe EGP fallback. Payment providers are abstracted (`backend/api/payments/gateways.py`); only `manual` is active — all real gateways (Stripe/Paymob/Fawry/Bank of Alexandria) are stubs that raise `NotImplementedError` → honest HTTP 501 → UI shows honest pending (no fake success).
- **Legal/privacy:** `backend/api/legal/` (Policy/PolicyVersion versioning, consent, cookies, DSAR, audit). Frontend `LegalCenter.tsx`, `PrivacyCenter.tsx`, `CookieConsentContext.tsx`.

Agent operating notes live in `AGENTS.md` (root). Prior deep audits live in `AUDIT_2026-09/`.

---

## 2. Completed features / changes merged to main (DONE)

All of the following are **merged into `origin/main` (`8a69256`)**. Local gates passed at merge time (tsc, vitest 15/15, vite build, Django check, migration checks, payments tests 34/34). They are **NOT yet deployed to production** unless stated.

- **PR #4** — users migration reconciliation (0005/0007_merge/0008) + CI on Python 3.12. *(This one IS on production — part of `fb97b14`.)*
- **PR #5** (`fb97b14` lineage) — legal/privacy/consent completion: full policy set seeded as **drafts**, audit-log wiring, payment-security clause, checkout legal placement. *(On production.)*
- **PR #6** (`fb97b14`) — EGP canonical base + display-only FX engine + honest checkout. *(On production.)*
- **PR #7** (`b69a3b0`) — legal hotfix: distinguish unpublished-known policy from unknown slug. *(In main, NOT on production.)*
- **PR #8** (`3df82f2`) — legal/privacy master roadmap + gap matrix (docs only). *(In main, NOT on production.)*
- **PR #9** (`da805fa`) — **production finalization / neutral UX** (this session's main work). *(In main, NOT on production.)*

### PR #9 finalization change (what it does)
Replaces customer-facing dev/lifecycle wording with neutral production UX. Copy/UI/data-only — **no migrations, no backend state-machine changes**. Files changed (12 code + 2 docs):
- `frontend/src/pages/LegalCenter.tsx` + `i18n/{en,ar}.json` — unpublished policy → neutral "This document is currently unavailable." (`legal.unavailable`); unknown slug → normal not-found; removed public draft banner + "pending legal review" subtitle; `requires_legal_review` kept internal; **no draft body exposed**.
- `frontend/src/pages/Profile.tsx` — removed non-functional OAuth "coming soon" stub section.
- `frontend/src/lib/featureCatalog.ts` + `pages/Features.tsx` — `bundles` status `partial`→`live`; removed Beta/Limited badges + limitation notes.
- `frontend/src/pages/Simulations.tsx` + `backend/api/simulations/views.py` — "Coming Soon" → neutral "Not available".
- `backend/api/analytics/views.py` — removed synthetic zero-progress placeholder (returns `[]`).
- `backend/api/ai_coach/views.py` — corrected stale "placeholder" comments (service is genuinely wired).
- `frontend/src/App.tsx` — removed public `/masar` dev-showcase route (component + `Masar*` code kept).
- `frontend/public/robots.txt` — disallow `/api/` + `/admin/` for Googlebot/Bingbot groups too.
- Docs: `AUDIT_2026-09/PRODUCTION_FINALIZATION_AUDIT.md`, `…_COMPLETION_MATRIX.md`.

---

## 3. Current development status

- **Code:** finalization work is complete and merged to `main` (`8a69256`). Local quality gates were green.
- **Production:** frozen at `fb97b14`. The finalization release is **built and ready but NOT deployed**.
- **Verification:** PR #9 is **NOT BROWSER VERIFIED** and **NOT DEPLOYED**. Verdict for the finalization release: **PARTIALLY VERIFIED** (merged, local gates green; live/browser pass outstanding).

---

## 4. Exact last completed step

The last successful action was: **the production deploy of `8a69256` was attempted and correctly HALTED at Step 1 (INSPECT) because the operator connected to the WRONG host.** No production change occurred. Details in §6. The last *successful* production deploy was `fb97b14` (on 2026-10-18, host `the production host`) — see `PRODUCTION_RELEASE_2026-10-18.md`.

---

## 5. Pending tasks / remaining requirements

1. **Deploy `8a69256` to production** (the finalization release). Deploy runbook: reuse the verified path in `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md` and the 2026-10-18 release report. Sequence: INSPECT → fresh DB backup (hard gate) → migration plan check (expect **no new migrations**) → `git merge --ff-only origin/main` → `uv sync --frozen` + `manage.py check` → `npm ci && npm run build` → publish `dist/` to `/var/www/eusam` (via `rsync -a --delete`; `/var/www` parent is root-owned, write INTO the existing ubuntu-writable dir) → `systemctl restart eusam-backend` → API smoke (`/api/v1/...`) → **browser smoke (EN/AR desktop+mobile)**.
2. **Browser-verify the finalization UX** live (the checklist is PENDING): legal neutral states, no draft bodies, Profile has no OAuth stub, Features has no Beta/Limited, Simulations neutral unavailable, Cookie Settings works, no raw i18n keys, RTL/LTR correct.
3. **Owner/legal actions (BLOCKED, not code):** see §7.

---

## 6. Known issues / blockers

- **DEPLOY BLOCKER (operational):** the finalization deploy attempt ran against the **wrong EC2 host** (another EC2 host) (Ubuntu 26.04, 13 GB disk, **no E-USAM installed** — no repo, no venv, no `pg_dump`, no `/var/www/eusam`, `eusam-backend` inactive/absent). Nothing was created or changed there. **Before resuming the deploy, confirm the correct production host is `the production host` and that `edu.usamif.com` still points at it.** If prod was genuinely moved/rebuilt, treat as an incident before deploying.
- **Deploy environment facts (host `the production host`):** no system `python` (use venv `…/backend/.venv/bin/python`); deploy key is `~/.ssh/eusam_deploy_ed25519` (set `git config core.sshCommand`); DB auth via `~/.pgpass` (0600) — the Django prod settings load the password from `backend/.env` `POSTGRES_PASSWORD`; write `~/.pgpass` from settings, don't echo it.
- **All 13 legal policies are DRAFT / 0 published.** Public legal pages intentionally show neutral "currently unavailable". Publishing requires legal review + owner facts (BLOCKED).
- **Shell note (dev machine, Windows/pwsh):** heavy commands sometimes show a phantom `^C`; redirect output to a file and re-read, or run via a background process.

---

## 7. True external/owner/legal blockers (BLOCKED — not code-fixable)

- `REQUIRES LEGAL REVIEW` — content for all 13 policy families (see `AUDIT_2026-09/E_USAM_LEGAL_PRIVACY_POLICIES_MASTER.md`, `LEGAL_OWNER_INPUTS_REQUIRED.md`). Do not invent or auto-publish.
- `REQUIRES BUSINESS CONFIGURATION` — refund/cancellation windows, tax/VAT, retention periods, legal entity details.
- `REQUIRES SECURITY REVIEW` — PCI/payment-security scope; DSAR deletion/export execution; enforce `legal_publish`/`privacy_handle` RBAC (declared in `payments.FinancePermission`, currently unenforced).
- `REQUIRES PAYMENT PROVIDER CONFIRMATION` — Bank of Alexandria (official docs/credentials/sandbox). See `BANK_OF_ALEXANDRIA_REQUIRED_INPUTS.md`. Do not invent endpoints/webhooks/3DS/refund.
- `REQUIRES FX PROVIDER CONFIGURATION` — external live FX provider; manual admin `ExchangeRate` rows work now.

Known incomplete features (documented, not faked to users): DSAR admin processing API/queue (Django-admin-only today), data-retention enforcement job (none exists; `DataRetentionRule` is reference config), signup/checkout policy-acceptance persistence (works once policies are published).

---

## 8. Important decisions & configuration

- EGP is the authoritative base/settlement currency; FX display-only; display never mutates base; missing/stale rate → EGP fallback. No USD pivot.
- No fake payment success anywhere; provider-unavailable → honest pending.
- Public UX must not show lifecycle/dev wording (draft/preview/beta/coming-soon/being-finalized/under-review); internal admin/backend states (policy draft/published/retired, payment pending/failed, DSAR states, audit) are preserved.
- Deploy discipline: branch → PR → CI → merge → backup → ff-only deploy of exact `origin/main` → migrate only if needed (never `--fake`) → build → restart only `eusam-backend` → smoke. Never hot-edit production.

---

## 9. Reference documents (in repo)

- `AUDIT_2026-09/PRODUCTION_FINALIZATION_AUDIT.md` + `…_COMPLETION_MATRIX.md` — this session's finalization audit/results.
- `AUDIT_2026-09/E_USAM_LEGAL_PRIVACY_POLICIES_MASTER.md` + `LEGAL_PRIVACY_MASTER_GAP_MATRIX.md` — legal roadmap + gap audit.
- `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md` — deploy runbook.
- `PRODUCTION_RELEASE_2026-10-18.md` — last successful production release (`fb97b14`) evidence. *(Currently an untracked local file — see §10.)*
- `LIVE_BROWSER_VERIFICATION_2026-10-18.md`, `POST_VERIFICATION_ACTION_MATRIX_2026-10-18.md` — verification artifacts from the `fb97b14` release. *(Untracked local files.)*
- `BANK_OF_ALEXANDRIA_REQUIRED_INPUTS.md`, `LEGAL_OWNER_INPUTS_REQUIRED.md` — owner input checklists.

---

## 10. Untracked local files (NOT in git)

These exist in the working tree on the dev machine but are **not committed** (left as-is; not part of this handover commit). Decide later whether to commit:
`PRODUCTION_RELEASE_2026-10-18.md`, `LIVE_BROWSER_VERIFICATION_2026-10-18.md`, `POST_VERIFICATION_ACTION_MATRIX_2026-10-18.md`, `AUDIT_2026-09/11_USAM_MASTER_LANDING_AUDIT.md`, `AUDIT_2026-09/MIGRATION_RECONCILIATION_PLAN.md`, `AUDIT_2026-09/PRODUCTION_UPGRADE_GAP_REPORT.md`, `AUDIT_2026-09/PRODUCTION_UPGRADE_PLAN.md`.

---

## 11. RECOMMENDED STARTING POINT FOR NEXT SESSION

1. **Confirm the production host.** SSH to `the production host` and run:
   `hostname; systemctl is-active eusam-backend; ls -ld /home/ubuntu/.openclaw/workspace-architect/E-USAM /var/www/eusam`
   Expect hostname `the production host`, `eusam-backend` active, both dirs present. If not, STOP — investigate where production actually lives before any deploy.
2. **Deploy `8a69256` to production** using the runbook in §5 (fresh backup first — hard gate; expect **no new migrations**).
3. **Run the live browser verification** (EN/AR × desktop/mobile) for the finalization UX.
4. Only after the live browser pass → update the release verdict to **LIVE VERIFIED**.
5. Owner/legal actions in §7 remain separate and are not required to deploy the finalization release.

**Do not** publish legal policies, add FX rates, configure payment providers, or deploy an unmerged commit as part of the finalization deploy.
