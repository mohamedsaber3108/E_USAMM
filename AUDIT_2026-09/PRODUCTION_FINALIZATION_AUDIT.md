# Production Finalization Audit + Phase 1 Results

**Goal:** Remove public-facing draft/preview/under-review/dev wording and placeholders across E-USAM; distinguish real incomplete features from copy-only issues; never expose draft legal bodies or invent facts.
**Branch:** `feat/production-finalization-neutral-ux` off `origin/main` `00a45c5` (includes merged legal hotfix PR #7 / `b69a3b0`).
**Legal direction:** Option A — neutral finished-product legal UX; no draft bodies, no publication, no invented facts.
**Hotfix handling (Decision 1):** SUPERSEDED — the hotfix's unpublished-vs-not-found mechanism is kept, but its "being finalized" copy is replaced with neutral wording.

## Classification key
PUBLIC_COPY_ONLY · REAL_INCOMPLETE_FEATURE · REAL_MISSING_CONTENT · INTERNAL_OPERATIONAL_STATE · EXTERNAL_DEPENDENCY · OWNER_INPUT_REQUIRED · LEGAL_INPUT_REQUIRED · SAFE_TO_KEEP_INTERNAL · REMOVE_FROM_PUBLIC_UI

---

## Findings + actions

### 1. Legal Center public lifecycle/review wording — FIXED
- **1.1** `legal.notPublished` ("being finalized and will be published", EN+AR) — rendered on `/legal` empty index. PUBLIC_COPY_ONLY → **FIXED**: replaced with neutral `legal.unavailable`.
- **1.2** `legal.draftNotice` public "working draft / legal review" banner, shown when `requires_legal_review`. REMOVE_FROM_PUBLIC_UI → **FIXED**: banner removed from `PolicyView`; key removed; flag kept internal only.
- **1.3** `legal.subtitle` "Working drafts…pending legal review" (EN+AR). PUBLIC_COPY_ONLY → **FIXED**: neutral subtitle.
- **1.4** valid-unpublished policy showed `legal.notFound` / (hotfix) `legal.notPublished`. → **FIXED**: unpublished → neutral `legal.unavailable` ("This document is currently unavailable." / "هذا المستند غير متاح حاليًا."); unknown slug → `legal.notFound` ("This document could not be found."); no draft body exposed; Back to Legal & Privacy Center kept.
- File: `frontend/src/pages/LegalCenter.tsx`, `frontend/src/i18n/{en,ar}.json`.

### 2. "Coming soon" — public — FIXED
- **2.1** Profile OAuth "coming soon" (`profile.oauthComingSoon`/`comingSoon` + disabled Google/GitHub rows). REAL_INCOMPLETE_FEATURE (OAuth linking not implemented) → **FIXED**: entire Connected Accounts stub section removed; unused icons/imports removed; real account features untouched. File: `frontend/src/pages/Profile.tsx`.
- **2.2** Simulations `sim.comingSoon` disabled button (`phase_count===0`). REAL_MISSING_CONTENT → **FIXED**: neutral `sim.unavailable` ("Not available"/"غير متاح"). File: `frontend/src/pages/Simulations.tsx`.
- **2.3** Simulations API "Content is coming soon." REAL_MISSING_CONTENT → **FIXED**: "This simulation is not available." File: `backend/api/simulations/views.py`.

### 3. Features page lifecycle badges — FIXED
- **3.1** `beta`/`partial` status badges + `limitation` notes on public `/features`. There were NO `beta` features; one `partial` (`bundles`) and three `limitation` notes (practice/simulations/bundles). Audited each: all 11 features map to real working routes.
  - **FIXED**: `bundles` promoted `partial`→`live` (feature works — browse/purchase-intent; payment honesty handled at checkout); 3 `limitation` notes removed; `Features.tsx` no longer renders status badges or limitation boxes. No feature hidden (none was truly dead). Files: `frontend/src/lib/featureCatalog.ts`, `frontend/src/pages/Features.tsx`.

### 4. Checkout honest payment states — COMPLETE (kept)
- `checkout.pendingProvider` / `providerUnavailable` describe real payment availability, not lifecycle. INTERNAL_OPERATIONAL_STATE / explicitly allowed by directive. **Unchanged.**

### 5. Backend provider/FX stubs — COMPLETE (kept)
- `gateways.py` NotImplementedError stubs, `payments/views.py` 501, `fx.py` FxProviderNotConfigured / "REQUIRES FX PROVIDER CONFIGURATION". Internal/operational; UI maps 501 → honest pending; raw strings not shown to users. **Unchanged** (removing them would fake completion).

### 6. Stub/fake data
- **6.2a** analytics `courses_progress` hardcoded `[{course_id:None,progress:0}]`. REAL fake data in response → **FIXED**: returns `[]` (honest empty; serializer is `ListField`). File: `backend/api/analytics/views.py`.
- **6.2b** ai_coach "placeholder" AI response. Investigated: `_get_ai_response` is genuinely wired to `get_ai_service()` + `get_ai_context_service()` + `coach_respond_with_course_detection()`. NOT fake → **COMPLETE**: only corrected two stale "placeholder" comments. File: `backend/api/ai_coach/views.py`.
- **6.1 / 6.3** `placeholder=` input hints + source TODO comments: SAFE_TO_KEEP_INTERNAL (false positives). Unchanged.

### 6.4 `/masar` dev showcase — FIXED
- `/masar` was an unlinked developer animation demo ("All expressions / All poses / Animation controls"). No nav/footer linked to it (orphan route). → **FIXED**: removed the `/masar` route + lazy import from `App.tsx`; **kept** `MasarShowcase.tsx` and all `Masar*` components (used by AICoach, Login, WelcomeOverlay, MasarCompanion, Tour). File: `frontend/src/App.tsx`.

### 7 / 8. SEO / robots / indexing — FIXED
- SEO metadata (`SEO.tsx`, i18n seo*) free of lifecycle/dev terms; `priceCurrency: 'EGP'`. COMPLETE.
- `robots.txt` existed but only the wildcard group disallowed `/api/` + `/admin/`; named bot groups (Googlebot/Bingbot) had `Allow: /` with no disallow (named groups override wildcard → admin was crawlable by Google). → **FIXED**: added `Disallow: /api/` + `/admin/` to Googlebot and Bingbot groups. Link-preview fetchers (Twitterbot/facebookexternalhit) left `Allow` (render OG cards, don't index). File: `frontend/public/robots.txt`.

### External / legal / owner blockers (NOT code-fixable)
- **7.1 Bank of Alexandria** — BLOCKED_EXTERNAL_DEPENDENCY (no docs/credentials; honest pending preserved).
- **7.2 External FX provider** — BLOCKED_EXTERNAL_DEPENDENCY (manual admin rates work; EGP fallback).
- **7.3 13 policy bodies** — BLOCKED_LEGAL_INPUT + BLOCKED_OWNER_INFORMATION (not published, not filled, not exposed; neutral unavailable UX in place).

---

## Files changed (Phase 1)
`frontend/src/pages/LegalCenter.tsx`, `frontend/src/i18n/en.json`, `frontend/src/i18n/ar.json`, `frontend/src/pages/Profile.tsx`, `frontend/src/lib/featureCatalog.ts`, `frontend/src/pages/Features.tsx`, `frontend/src/pages/Simulations.tsx`, `frontend/src/App.tsx`, `frontend/public/robots.txt`, `backend/api/simulations/views.py`, `backend/api/analytics/views.py`, `backend/api/ai_coach/views.py`.

## Orphaned i18n keys (harmless; not rendered)
`profile.oauthComingSoon`, `profile.comingSoon`, `profile.connect`, `profile.connectedAccounts`, `features.status.beta`, `features.status.partial`. Left to keep the diff tight; safe to prune later.

## Quality gates (all green)
- `tsc --noEmit` = 0 · `vitest run` = 15/15 · `vite build` = 0 (MasarShowcase chunk no longer emitted)
- `manage.py check` = 0 (3 silenced; benign `django_ratelimit.W001` + `dj_rest_auth` deprecations)
- `makemigrations --check --dry-run` = "No changes detected" · `migrate --plan` = "No planned migration operations"
- `payments.test_fx` + `test_provider_resolution` + `test_security_ownership` = **34/34 OK**

**NOT BROWSER VERIFIED. NOT DEPLOYED. Branch committed, not merged.**
