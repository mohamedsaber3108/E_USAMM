# Production Finalization Audit (Phase 0 — read-only)

**Scope:** Remove public-facing draft/preview/under-review/dev wording and placeholders across the E-USAM product; distinguish real incomplete features from copy-only issues; never expose draft legal bodies or invent facts.
**Repo state audited:** latest fetched `origin/main` = `a147742b990034b58a9bcffa31ff6a6a7272b90d`; working tree on `docs/legal-privacy-master-audit`.
**Legal direction in force:** Option A — neutral finished-product legal UX; no draft bodies, no publication, no invented facts.
**No code was edited in Phase 0.**

## Pending-hotfix overlap (git gate, read-only)
- `fix/legal-footer-unpublished-ux` @ `b69a3b08916ccf079c5aa36df84cd62b97c92530` is **NOT** an ancestor of `origin/main` (`merge-base --is-ancestor` exit = 1). The hotfix is still unmerged.
- That hotfix edits `frontend/src/pages/LegalCenter.tsx`. Several of the highest-priority findings below are in the **same file / same i18n keys**. Any Phase 1 implementation touching `LegalCenter.tsx` or `legal.notPublished`/`legal.notFound` **overlaps** with the pending hotfix and must be reconciled first (see Recommended order).

## Classification key (per item)
PUBLIC_COPY_ONLY · REAL_INCOMPLETE_FEATURE · REAL_MISSING_CONTENT · INTERNAL_OPERATIONAL_STATE · EXTERNAL_DEPENDENCY · OWNER_INPUT_REQUIRED · LEGAL_INPUT_REQUIRED · SAFE_TO_KEEP_INTERNAL · REMOVE_FROM_PUBLIC_UI

---

## 1. Legal Center — public lifecycle/review wording (HIGHEST PRIORITY)

### 1.1 `legal.notPublished`
- **Files/keys:** `frontend/src/i18n/en.json` `legal.notPublished` = "Our policies are being finalized and will be published here shortly."; `frontend/src/i18n/ar.json` `legal.notPublished` = "يجري وضع سياساتنا في صيغتها النهائية وسيتم نشرها هنا قريبًا."
- **Rendered publicly:** YES — `LegalCenter.tsx` `LegalIndex` shows it when `policies.length === 0` (always true today: 0 published).
- **Root cause:** copy explicitly describes lifecycle ("being finalized", "will be published"). Violates core rule.
- **Represents:** copy-only issue (the empty state itself is legitimate; only the wording is wrong).
- **Class:** PUBLIC_COPY_ONLY → REMOVE_FROM_PUBLIC_UI (replace with neutral finished-product copy, e.g. a plain "No legal documents are currently available." — no lifecycle language).
- **Overlap with hotfix:** HIGH (same file + legal keys).
- **Code work:** yes (i18n copy). **Migration/config/admin/legal input:** none.

### 1.2 `legal.draftNotice`
- **Files/keys:** `en.json` `legal.draftNotice` = "This is a working draft and not final legal text…require configuration and professional legal review before use."; `ar.json` equivalent.
- **Rendered publicly:** CONDITIONALLY — `LegalCenter.tsx` `PolicyView` renders it when `policy.requires_legal_review` is true. Not reachable today (no published policy to view), but it WOULD show the moment any policy is published while `requires_legal_review=True`.
- **Root cause:** customer-facing "working draft / legal review" banner.
- **Represents:** copy-only + latent exposure risk.
- **Class:** REMOVE_FROM_PUBLIC_UI (public pages must never show a "draft/review" banner; the `requires_legal_review` flag stays INTERNAL and must not gate public copy).
- **Overlap with hotfix:** HIGH (same file).
- **Code work:** yes (remove the public draft banner block; keep flag internal). **Legal input:** none to remove; publishing real text is separate.

### 1.3 `legal.subtitle`
- **Files/keys:** `en.json` `legal.subtitle` = "The policies that govern your use of E-USAM. Working drafts are clearly marked and pending legal review."; `ar.json` `legal.subtitle` = "...المسوّدات العاملة موضّحة بوضوح وقيد المراجعة القانونية."
- **Rendered publicly:** YES — Legal Center header subtitle (always visible).
- **Root cause:** states "working drafts…pending legal review" on a public page.
- **Class:** PUBLIC_COPY_ONLY → REMOVE_FROM_PUBLIC_UI (neutral subtitle, no draft/review mention).
- **Overlap with hotfix:** MEDIUM (i18n only, but same feature).
- **Code work:** yes (copy). **Other:** none.

### 1.4 Per-policy unavailable state (the hotfix's subject)
- **Files/keys:** `LegalCenter.tsx` `PolicyView` not-found branch; `legal.notFound` ("This policy could not be found.").
- **Rendered publicly:** YES for every `/legal/<slug>` (all slugs 404 today → all show notFound).
- **Root cause:** valid-but-unpublished policy shows "not found" (misleading) — this is exactly what the pending hotfix addresses, but the hotfix routes it to `legal.notPublished` ("being finalized"), which **Option A now disallows**.
- **Represents:** copy-only + overlap conflict.
- **Class:** REMOVE_FROM_PUBLIC_UI / reconcile with hotfix. Under Option A: valid-unpublished → neutral "This document is currently unavailable." (NEW key, no lifecycle reason); invalid slug → normal not-found. The hotfix's `legal.notPublished` target must be swapped to the neutral string.
- **Overlap with hotfix:** DIRECT CONFLICT — must reconcile (hotfix uses `legal.notPublished`; Option A needs a neutral key instead).
- **Code work:** yes. **Legal input:** none for the neutral state; publishing content is separate (blocker).

### 1.5 LegalCenter file docstring
- **File:** `LegalCenter.tsx` top comment "honest about draft/review status."
- **Rendered publicly:** NO (source comment).
- **Class:** SAFE_TO_KEEP_INTERNAL (cosmetic; update when editing the file).

---

## 2. "Coming soon" — public

### 2.1 Profile OAuth "coming soon"
- **Files/keys:** `frontend/src/pages/Profile.tsx` renders `profile.oauthComingSoon` ("🔗 OAuth integrations (Google, GitHub) are coming soon!") + two `profile.comingSoon` ("Coming soon") badges on Google/GitHub connect rows. `en.json`/`ar.json` `profile.oauthComingSoon`, `profile.comingSoon`.
- **Rendered publicly:** YES (authenticated Profile → Connected Accounts).
- **Root cause:** "coming soon" for a feature not built.
- **Represents:** REAL_INCOMPLETE_FEATURE (OAuth account-linking UI is a stub).
- **Class:** REAL_INCOMPLETE_FEATURE. Options per Phase 14: either (a) implement OAuth linking if in scope, or (b) remove the Connected-Accounts section entirely until built (do NOT leave "coming soon"). Recommended: remove the section (SocialLoginButtons for login already exist separately; account-linking is a distinct unbuilt feature).
- **Overlap with hotfix:** none.
- **Code work:** yes. **Other:** none (login social buttons unaffected).

### 2.2 Simulations "Coming Soon" button
- **Files/keys:** `frontend/src/pages/Simulations.tsx` renders `sim.comingSoon` ("Coming Soon") on a disabled button for simulations flagged not-playable; `en.json`/`ar.json` `sim.comingSoon`.
- **Rendered publicly:** YES (Simulations catalog, per-item).
- **Root cause:** some simulations have no playable content yet.
- **Represents:** REAL_MISSING_CONTENT (per-item), gated by a real backend flag.
- **Class:** REAL_MISSING_CONTENT. Phase 8/14: a per-item "not available" is a DATA condition, but "Coming Soon" is lifecycle wording. Recommended: either hide unplayable simulations from the public catalog, or show a neutral per-item state ("Not available") — not "Coming Soon". If simulations are in launch scope and simply lack seeded content, that's a content blocker to record.
- **Overlap with hotfix:** none.
- **Code work:** yes (copy/visibility). **Content:** simulation content seeding (owner/content).

### 2.3 Simulations API "coming soon"
- **File:** `backend/api/simulations/views.py` → `{'error': 'This simulation is not yet configured for play. Content is coming soon.'}`.
- **Rendered publicly:** YES (API error surfaced to the player UI).
- **Root cause:** same as 2.2 at the API layer.
- **Class:** REAL_MISSING_CONTENT → REMOVE_FROM_PUBLIC_UI wording (return a neutral "This simulation is not available." without "coming soon").
- **Code work:** yes (string). **Content:** as 2.2.

---

## 3. Features page — public lifecycle badges

### 3.1 `beta` / `partial` status badges + `limitation` notes
- **Files/keys:** `frontend/src/lib/featureCatalog.ts` (`FeatureStatus = 'live' | 'beta' | 'partial'`, per-feature `limitation`); `frontend/src/pages/Features.tsx` renders a `<Badge>` with `features.status.beta` ("Beta"/"تجريبي") or `features.status.partial` ("Limited"/"محدود") and a `limitation` warning box; `en.json`/`ar.json` `features.status.beta|partial`.
- **Rendered publicly:** YES (public `/features` page).
- **Root cause:** customer-facing lifecycle labels ("Beta", "Limited") + "known gap" notes.
- **Represents:** mixed — "Beta"/"Limited" are lifecycle/dev labels (disallowed unless the product is intentionally beta, which E-USAM is not); each `limitation` string may indicate a REAL feature gap.
- **Class:** REMOVE_FROM_PUBLIC_UI for the status badges + limitation boxes. For each feature currently `beta`/`partial`: either promote to `live` (if actually complete) or remove it from the public catalog (if genuinely incomplete) — do NOT keep a public "Beta/Limited" tag. The per-feature `limitation` texts must be reviewed as potential REAL_INCOMPLETE_FEATURE items (needs a per-feature pass in Phase 1).
- **Overlap with hotfix:** none.
- **Code work:** yes. **Owner input:** which features are launch-complete (to decide promote vs remove).

---

## 4. Checkout — honest payment states (KEEP; not dev wording)

### 4.1 `checkout.pendingProvider` / `checkout.providerUnavailable`
- **Files/keys:** `frontend/src/pages/Checkout.tsx`; `en`/`ar` `checkout.pendingProvider`, `checkout.providerUnavailable` ("Online card payment is not yet available…").
- **Rendered publicly:** YES (paid checkout when no real provider).
- **Root cause:** honest payment-availability state, NOT a development status.
- **Represents:** INTERNAL_OPERATIONAL_STATE surfaced honestly (allowed by Phase 5/14: "do not fake success; honest pending is required").
- **Class:** SAFE_TO_KEEP_INTERNAL (public but legitimate). The phrase "not yet available" here describes a real payment-availability condition, not product lifecycle. **Keep.** Optional: soften wording to avoid the literal "yet", but functionally correct and explicitly permitted. Underlying driver (Bank of Alexandria) = EXTERNAL_DEPENDENCY / BLOCKED (see 7.1).
- **Code work:** optional copy only. **External:** payment provider.

---

## 5. Backend provider/FX stubs (INTERNAL; keep)

### 5.1 `NotImplementedError` / 501 / `REQUIRES … CONFIGURATION`
- **Files:** `backend/api/payments/gateways.py` (Stripe/Paymob/Fawry/BankOfAlexandria stubs raise `NotImplementedError` with config instructions), `backend/api/payments/views.py` (checkout/webhook/refund → HTTP 501 when provider unconfigured), `backend/api/payments/fx.py` (`ExternalRateProvider` raises `FxProviderNotConfigured`, "REQUIRES FX PROVIDER CONFIGURATION").
- **Rendered publicly:** PARTIALLY — the 501 responses reach the client, but the UI maps them to the honest pending state (4.1), not raw text. The `REQUIRES …` strings are in exceptions/logs, not shown verbatim to users.
- **Represents:** INTERNAL_OPERATIONAL_STATE / EXTERNAL_DEPENDENCY — correct, honest, no-fake-success design.
- **Class:** SAFE_TO_KEEP_INTERNAL. **Do not alter** the state machine or remove the honest 501 behavior (Phase 14 explicitly forbids faking completion). Confirm the client never prints the raw exception string (it doesn't — Checkout maps 501 → `pendingProvider`).
- **Code work:** none. **External:** provider docs/credentials.

---

## 6. Placeholders, TODO/FIXME, demo (internal / non-rendered)

### 6.1 `placeholder=` form attributes (input hints)
- **Files:** Login/Register/VerifyEmail/MFAVerify/ResetPassword/CourseCatalog/Simulations/AIWorkspace/AdminSimulationGenerator etc. (`placeholder="you@example.com"`, `placeholder="123456"`, i18n `*.search` placeholders).
- **Rendered publicly:** YES (as HTML input placeholders) — but these are legitimate UX hints, NOT lifecycle/dev wording.
- **Class:** SAFE_TO_KEEP_INTERNAL (false positives for the "placeholder" keyword).

### 6.2 Backend `# Placeholder` comments & stub AI response
- **Files:** `backend/api/analytics/views.py` (`"courses_progress": [{"course_id": None, "progress": 0}]  # Placeholder`), `backend/api/ai_coach/views.py` (`# Get AI response (placeholder - integrate with actual AI service)`).
- **Rendered publicly:** analytics placeholder MAY surface as a zeroed data point in an analytics endpoint; ai_coach comment is internal but the `_get_ai_response` behind it may be a stub.
- **Represents:** 6.2a analytics = possible REAL_INCOMPLETE_FEATURE (hardcoded zero progress); 6.2b ai_coach = REAL_INCOMPLETE_FEATURE if the coach reply is canned.
- **Class:** REAL_INCOMPLETE_FEATURE (needs Phase 1 verification of whether these reach users with fake data). Do NOT ship fake analytics (Phase 3). Requires tracing actual render.
- **Code work:** investigate + fix or neutral-empty. **Other:** none.

### 6.3 TODO/FIXME in source
- **Files:** `backend/api/payments/gateways.py` ("the TODOs mark the only provider-specific work"), misc.
- **Rendered publicly:** NO (source comments).
- **Class:** SAFE_TO_KEEP_INTERNAL.

### 6.4 `MasarShowcase` "demo", Ar `features.status.beta='تجريبي'`
- `MasarShowcase.tsx` docstring "Interactive demo" = internal comment (route `/masar` exists; verify it's not a dev-only showcase exposed publicly). Ar `تجريبي` = the Features beta label (same as 3.1).
- **Class:** `/masar` → REQUIRES Phase-1 check (is it a real product page or a dev showcase?); Ar beta label → see 3.1.

---

## 7. Legal content + external blockers (NOT fixable in code)

### 7.1 Bank of Alexandria (payment provider)
- **Class:** EXTERNAL_DEPENDENCY / BLOCKED. No official docs/credentials. Keep honest pending (4.1). Do not invent endpoints/webhooks/3DS/refund/signatures.

### 7.2 External FX provider
- **Class:** EXTERNAL_DEPENDENCY. Manual admin rates work now; external provider stub stays. EGP fallback is correct. Not a public-wording issue.

### 7.3 13 policy families — content
- **Class:** LEGAL_INPUT_REQUIRED + OWNER_INPUT_REQUIRED. All 13 seeded EN+AR as draft; 0 published; bodies carry `[LEGAL ENTITY NAME REQUIRED]`, governing law, refund windows, retention periods, PCI scope, DPA status, etc. Cannot publish or fill without owner/counsel. Public pages must show neutral unavailable states (per Option A), never the drafts or placeholders. (Full per-family table in the completion matrix.)

---

## 8. SEO / metadata
- **Checked:** `frontend/src/components/SEO.tsx` (schema Offer `priceCurrency` = `EGP` after prior fix; no test/staging/draft terms), i18n `seoTitle`/`seoDesc` across pages — no "test/staging/preview/draft/beta" found in SEO strings.
- **Class:** COMPLETE (no SEO lifecycle wording found). Confirm in Phase 1 that admin/private routes aren't indexed (sitemap/robots) — not yet verified.

---

## 9. Transient UI states (false positives — KEEP)
- Arabic "جاري التحميل/التسجيل/الإرسال/التحقق" and English "loading/submitting/verifying/enrolling" are legitimate in-progress indicators, NOT lifecycle/dev wording.
- **Class:** SAFE_TO_KEEP_INTERNAL (do not touch).

---

## Overlap summary with pending hotfix
- Items **1.1, 1.2, 1.3, 1.4** all touch `frontend/src/pages/LegalCenter.tsx` and/or the `legal.*` i18n keys that `fix/legal-footer-unpublished-ux` (`b69a3b0`) modifies. Implementing them before the hotfix is in `main` would create a merge conflict and could regress the hotfix. **The hotfix's chosen copy (`legal.notPublished` = "being finalized") is itself now disallowed under Option A** — so the hotfix and this finalization must be reconciled into a single consistent legal-UX change (neutral "currently unavailable", no lifecycle wording).
- All other sections (2, 3, 6.2, SEO) are independent of the hotfix.
