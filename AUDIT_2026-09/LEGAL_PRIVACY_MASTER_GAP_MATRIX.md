# Legal / Privacy Master — Implementation Gap Matrix

**Audited against:** `AUDIT_2026-09/E_USAM_LEGAL_PRIVACY_POLICIES_MASTER.md`
**Repository state audited:** `fb97b14` (production baseline) on docs branch `docs/legal-privacy-master-audit`
**Hotfix under review (unchanged by this audit):** `fix/legal-footer-unpublished-ux` @ `b69a3b08916ccf079c5aa36df84cd62b97c92530`
**Method:** direct code reads + codebase trace. "IMPLEMENTED" is used ONLY where a flow is connected end-to-end, not where code merely exists.

> Verified live earlier (release report 2026-10-18): `PolicyVersion` = 26 rows, **all draft, published_count = 0**; `/api/v1/legal/policies/current/` → `{"policies":[]}`; FX EGP fallback; providers manual-only. Those live facts anchor the "current production behavior" column.

## Classification legend
IMPLEMENTED · PARTIALLY IMPLEMENTED · NOT IMPLEMENTED · REQUIRES LEGAL REVIEW · REQUIRES BUSINESS CONFIGURATION · REQUIRES SECURITY REVIEW · REQUIRES PAYMENT PROVIDER CONFIRMATION · REQUIRES FX PROVIDER CONFIGURATION · NOT APPLICABLE

---

## A. Core platform requirements (master §§1–20)

### §1 — Unpublished-vs-not-found legal display
- **Classification:** PARTIALLY IMPLEMENTED (fix prepared, not deployed)
- **Current implementation:** `frontend/src/pages/LegalCenter.tsx` `PolicyView` currently renders `legal.notFound` for any 404. The fix on `fix/legal-footer-unpublished-ux` (`b69a3b0`) reads the 404 `detail` and shows `legal.notPublished` for "No published version." vs `legal.notFound` for "Policy not found."
- **Files:** `frontend/src/pages/LegalCenter.tsx`; backend 404 source `backend/api/legal/views.py` `PolicyDetailView` (`detail` strings "No published version." / "Policy not found.").
- **DB/migration:** none.
- **Current production behavior:** production (`fb97b14`) still shows "could not be found" for valid unpublished policies; fix NOT deployed.
- **Missing work:** merge + deploy the hotfix via PR/CI; browser re-verify.
- **Blocking dependency:** PR CI + merge approval (owner).
- **Code work required:** done (committed, awaiting deploy). **Migration:** no. **Owner/legal action:** no.

### §2 — Canonical public legal routes
- **Classification:** IMPLEMENTED (routing) / PARTIALLY IMPLEMENTED (serving content)
- **Current implementation:** `frontend/src/App.tsx` defines `/legal`, `/legal/:slug`, `/privacy-center` (protected). Backend `backend/api/legal/urls.py` exposes `policies/current/`, `policies/<slug>/`. Slugs in seed migrations match the master's canonical set.
- **Files:** `frontend/src/App.tsx`; `backend/api/legal/urls.py` + `views.py`.
- **DB/migration:** slugs seeded in `0002`/`0005`.
- **Current production behavior:** routes resolve; every `/legal/<slug>/` returns 404 (all drafts) → pages render empty/not-available states.
- **Missing work:** none structural; content only becomes visible on publish.
- **Blocking dependency:** policy publication (owner/legal).
- **Code work:** no. **Migration:** no. **Owner/legal action:** yes (to serve content).

### §3 — Canonical policy inventory (13 families seeded)
- **Classification:** IMPLEMENTED (all 13 seeded as drafts)
- **Current implementation:** `0002` seeds 7 (terms, privacy, cookies, refund, payment_terms, ai_data, acceptable_use); `0005` seeds 6 (data_retention, security, third_party, intl_transfers, business_terms, government_terms). Each EN + AR, `requires_legal_review=True`.
- **Files:** `backend/api/legal/migrations/0002_seed_legal_baseline.py`, `0005_seed_remaining_policies_and_payment_security.py`; model `backend/api/legal/models.py` `POLICY_TYPES`.
- **DB/migration:** yes (`0002`, `0003`, `0005`).
- **Current production behavior:** 26 `PolicyVersion` rows (13 × EN/AR), all `draft`.
- **Missing work:** none for existence; content completion + publication is per-family (see §C).
- **Code work:** no. **Migration:** no (unless new families added). **Owner/legal action:** yes (content + publish).

### §4 — Consent architecture (evidence, not UI state)
- **Classification:** IMPLEMENTED
- **Current implementation:** `ConsentPurpose` + `ConsentRecord` (status granted/withdrawn, `source`, `superseded_at` for full history). `ConsentView` GET returns latest non-superseded state; PUT supersedes prior + creates new + writes `LegalAuditLog`; rejects withdrawing a required purpose.
- **Files:** `backend/api/legal/models.py` (ConsentPurpose/ConsentRecord), `backend/api/legal/views.py` ConsentView; consumed by `frontend/src/pages/PrivacyCenter.tsx`, `frontend/src/pages/Register.tsx`.
- **DB/migration:** `legal 0001` + seeded purposes (`marketing_email`, `ai_personalization`) in `0002`.
- **Current production behavior:** consent grant/withdraw works and audits; captured fields = purpose/granted/source/timestamp/user.
- **Missing work:** master §4 also lists locale + optional IP/device metadata — not captured (locale not stored on ConsentRecord; IP/device intentionally omitted → REQUIRES LEGAL REVIEW before adding).
- **Code work:** optional (add locale) — not required. **Migration:** only if fields added. **Owner/legal action:** REQUIRES LEGAL REVIEW for any IP/device capture.

### §5 — Signup legal links + acceptance
- **Classification:** PARTIALLY IMPLEMENTED
- **Current implementation:** `Register.tsx` has mandatory Terms checkbox (blocks submit), separate marketing opt-in, links to `/legal/terms` + `/legal/privacy`. After register it best-effort calls `legalApi.acceptPolicy(terms.id,'signup')`.
- **Files:** `frontend/src/pages/Register.tsx`; backend `AcceptPolicyView` (`views.py`), `UserPolicyAcceptance` model.
- **DB/migration:** `UserPolicyAcceptance` table (`legal 0001`).
- **Current production behavior:** **acceptance is NOT persisted today** — `getCurrentPolicies()` returns no `terms` (draft), so `terms` is undefined and `acceptPolicy` is never called. The checkbox gates the UI only. Backend accept endpoint is sound once a published version exists.
- **Missing work:** persistence begins working automatically once Terms is published; consider a hard gate if acceptance must be guaranteed.
- **Blocking dependency:** Terms publication.
- **Code work:** no (works on publish); optional hardening. **Migration:** no. **Owner/legal action:** yes (publish Terms).

### §6 — Checkout legal links + acceptance
- **Classification:** PARTIALLY IMPLEMENTED
- **Current implementation:** `Checkout.tsx` shows links to `/legal/payment-terms`, `/legal/refund`, `/legal/terms`; required `agreeTerms` gate; no fake success; free→granted, redirect→gateway, else/501→honest pending; `hasRealProvider` excludes `manual`; paid cannot bypass.
- **Files:** `frontend/src/pages/Checkout.tsx`.
- **DB/migration:** none for the gate.
- **Current production behavior:** gate + honest states work live; **no `UserPolicyAcceptance` is written for the checkout context** (checkbox is UI-only; `method='checkout'` exists in model but is unused).
- **Missing work:** if versioned checkout acceptance is required, wire `acceptPolicy(..., 'checkout')` for payment_terms/refund/terms (only meaningful once those are published).
- **Blocking dependency:** policy publication + a decision on whether checkout acceptance must be persisted.
- **Code work:** yes (small) — but only after publish. **Migration:** no. **Owner/legal action:** yes.

### §7 — Cookie consent & preferences
- **Classification:** IMPLEMENTED
- **Current implementation:** banner (first-visit, equal Accept/Reject/Customize), 4 granular categories, necessary always-on, persistence (localStorage + backend via `consent_id`), reopen from footer (`openPreferences`), analytics gated OFF until consent.
- **Files:** `frontend/src/contexts/CookieConsentContext.tsx`, `frontend/src/components/CookieConsentBanner.tsx`, `frontend/src/components/Footer.tsx` (Cookie Settings button), `frontend/src/lib/analytics.ts`; backend `CookieCategory/CookieConsent` models + `CookieCategoriesView`/`CookiePreferencesView`.
- **DB/migration:** `legal 0001` + seeded categories in `0002`.
- **Current production behavior:** end-to-end working; analytics stays off without consent.
- **Missing work:** cookie `policy_version` is a hardcoded `'1.0.0-draft'` string, not a resolved published version id (acceptable while Cookie Policy is draft).
- **Code work:** minor (resolve real version after publish). **Migration:** no. **Owner/legal action:** publish Cookie Policy.

### §8 — Privacy Center / DSAR
- **Classification:** PARTIALLY IMPLEMENTED
- **Current implementation (user side):** `PrivacyRequest`/`PrivacyRequestEvent` models; create sets `submitted`, deletion/export → `verifying` (never auto-execute) + audit; owner-scoped list/detail. `PrivacyCenter.tsx` submits access/export/deletion/complaint and lists status.
- **Files:** `backend/api/legal/models.py` (PrivacyRequest*), `backend/api/legal/views.py` (PrivacyRequest*), `frontend/src/pages/PrivacyCenter.tsx`, `backend/api/legal/admin.py` (PrivacyRequestAdmin).
- **DB/migration:** `legal 0001`.
- **Current production behavior:** users can submit + track; sensitive requests gated to `verifying`.
- **Missing work:** (1) NO staff/admin DSAR processing API or queue UI — only Django admin; no assignment/SLA automation; (2) `correction` and `withdrawal` request types exist in the model but are not surfaced as UI buttons; (3) no export/deletion processor hooks (no actual execution).
- **Blocking dependency:** admin workflow build + processing hooks; identity-verification process (owner).
- **Code work:** yes (admin DSAR API/UI + processor hooks). **Migration:** possibly (assignment/workflow fields exist already). **Owner/legal action:** REQUIRES BUSINESS CONFIGURATION (SLA/verification) + REQUIRES SECURITY REVIEW (deletion/export execution).

### §9 — Policy versioning
- **Classification:** PARTIALLY IMPLEMENTED
- **Current implementation:** `PolicyVersion` tracks type/slug/language/version/title/body/status/effective_date/`created_by`/summary/release_group/requires_legal_review; `current_version()` resolves published-only with jurisdiction/audience fallback; old versions preserved (CASCADE but not overwritten).
- **Files:** `backend/api/legal/models.py` (Policy/PolicyVersion).
- **DB/migration:** `legal 0001`, status choices widened in `0004`.
- **Current production behavior:** versioning model sound; public resolution excludes drafts.
- **Missing work:** master §9 asks for `reviewer` and `retirement_date` and `superseded version` link — NOT present (only `created_by`; retire is a status, not dated/linked). Lifecycle `DRAFT→IN_REVIEW→APPROVED→PUBLISHED→RETIRED` exists as status values (`under_review`/`approved`) but no workflow transitions enforce it.
- **Code work:** optional (add reviewer/retirement_date/supersede link + transitions). **Migration:** yes if fields added. **Owner/legal action:** no (structural).

### §10 — Publication safety
- **Classification:** IMPLEMENTED
- **Current implementation:** public endpoints filter `PUBLIC_STATUSES=("published","current")`; `include_drafts` only for `is_staff` + `?preview=1`; `0003_unpublish_seed_drafts` forced seeds to draft; admin `save_model` writes audit on status change; versions preserved.
- **Files:** `backend/api/legal/models.py` `current_version`, `backend/api/legal/views.py` (preview gate), `backend/api/legal/admin.py` (audit on publish), `backend/api/legal/migrations/0003_unpublish_seed_drafts.py`.
- **Current production behavior:** verified live — 0 published, drafts never served.
- **Missing work:** none (no auto-publish anywhere; confirmed).
- **Code work:** no. **Migration:** no. **Owner/legal action:** publish is deliberate manual action.

### §11 — Public empty states (EN/AR copy)
- **Classification:** PARTIALLY IMPLEMENTED
- **Current implementation:** `legal.notPublished`, `legal.notFound`, `legal.backToCenter` exist in `en.json` + `ar.json`. Index uses `legal.notPublished`; per-policy (after hotfix) will too.
- **Files:** `frontend/src/i18n/en.json`, `frontend/src/i18n/ar.json`, `frontend/src/pages/LegalCenter.tsx`.
- **Missing work:** master §11 specifies a distinct per-policy Arabic string (`يجري حاليًا استكمال ومراجعة هذه السياسة...`); current fix reuses the shared `legal.notPublished` AR text (accurate but less specific). Copy refinement only — explicitly NOT part of the current hotfix per owner instruction.
- **Code work:** optional (add a per-policy key). **Migration:** no. **Owner/legal action:** no.

### §12 — Footer legal section
- **Classification:** IMPLEMENTED
- **Current implementation:** Footer Legal column links `/legal`, `/legal/privacy`, `/legal/terms`, `/legal/refund` + Cookie Settings button (`openPreferences`); Privacy Center in Account column. No `#` placeholders, keyboard-accessible, EN/AR, responsive.
- **Files:** `frontend/src/components/Footer.tsx`.
- **Current production behavior:** links navigate correctly; detail pages show not-available until publish (the §1 UX point).
- **Missing work:** master recommends adding Payment Terms to the footer (optional).
- **Code work:** optional. **Migration:** no. **Owner/legal action:** no.

### §13 — EN / AR + RTL/LTR
- **Classification:** PARTIALLY IMPLEMENTED
- **Current implementation:** every policy seeded EN + AR; RTL handled globally (`frontend/src/i18n/index.ts` sets `document.dir='rtl'` for `ar`); legal/consent/cookie i18n keys present both languages.
- **Files:** `frontend/src/i18n/index.ts`, `en.json`, `ar.json`; seed migrations (AR bodies).
- **Missing work:** AR legal bodies are **draft, not independently legally reviewed**; localized dates/number formatting on legal pages not separately verified; raw-key scan + RTL visual pass are browser-verification items (not yet done).
- **Code work:** no (structure present). **Migration:** no. **Owner/legal action:** REQUIRES LEGAL REVIEW (Arabic text) + browser verification.

### §14 — Accessibility
- **Classification:** PARTIALLY IMPLEMENTED
- **Current implementation:** LegalCenter uses semantic headings, breadcrumb `nav`, focus-visible rings, `aria-hidden` on decorative icons; cookie banner documented RTL/focus-safe.
- **Files:** `frontend/src/pages/LegalCenter.tsx`, `frontend/src/components/CookieConsentBanner.tsx`.
- **Missing work:** no formal a11y audit (contrast, screen-reader labels, modal focus trapping) performed; full WCAG validation requires manual testing with assistive technologies + expert review.
- **Code work:** possibly (after audit). **Migration:** no. **Owner/legal action:** a11y review recommended.

### §15 — Admin (policy lifecycle)
- **Classification:** PARTIALLY IMPLEMENTED
- **Current implementation:** Django admin `PolicyAdmin` + `PolicyVersionAdmin` (create/edit draft, status change, audit on save), inlines, filters, retention/processor/consent/DSAR admins.
- **Files:** `backend/api/legal/admin.py`.
- **Missing work:** no version compare/diff UI; no in-admin draft preview button; publish/retire are plain status-dropdown edits, not guarded actions; no "current published" badge beyond status column.
- **Code work:** yes (optional admin UX). **Migration:** no. **Owner/legal action:** no.

### §16 — Audit events
- **Classification:** PARTIALLY IMPLEMENTED
- **Current implementation:** `LegalAuditLog` written for consent grant/withdraw, DSAR submit, and policy create/status-change (admin). `PrivacyRequestEvent` logs DSAR state notes.
- **Files:** `backend/api/legal/views.py`, `backend/api/legal/admin.py`, `backend/api/legal/models.py` (LegalAuditLog, PrivacyRequestEvent).
- **Missing work:** NOT logged to `LegalAuditLog`: policy acceptance, cookie-preference changes, and later DSAR status transitions (those write `PrivacyRequestEvent` only). Master §16 wants review-submission/publish/retire/completion/deletion-execution events — publish/retire covered; review-submission + deletion-execution not (no such flows yet).
- **Code work:** yes (optional, add acceptance/cookie audit). **Migration:** no. **Owner/legal action:** no.

### §17 — Secrets hygiene
- **Classification:** IMPLEMENTED / NOT APPLICABLE to these docs
- **Current implementation:** no secrets in legal models/migrations/docs; this audit prints none. (Repo has a documented history of credential incidents — none introduced by legal work.)
- **Missing work:** none for legal scope.
- **Code work:** no. **Migration:** no. **Owner/legal action:** ongoing security hygiene (general).

### §18 — Bank of Alexandria readiness
- **Classification:** REQUIRES PAYMENT PROVIDER CONFIRMATION
- **Current implementation:** adapter scaffold only; providers endpoint returns `["manual"]`; no invented credentials/endpoints.
- **Files:** `backend/api/payments/gateways.py` (adapter scaffold), `backend/config/settings/base.py` (`BANK_OF_ALEXANDRIA_*` default empty).
- **Current production behavior:** manual-only → honest pending checkout (verified live).
- **Missing work:** official docs, sandbox, 3DS/webhook/signature/refund/idempotency/reconciliation semantics.
- **Code work:** blocked until confirmed. **Migration:** TBD. **Owner/legal action:** obtain provider documentation/credentials.

### §19 — FX readiness
- **Classification:** IMPLEMENTED (display layer) / REQUIRES FX PROVIDER CONFIGURATION (live rates)
- **Current implementation:** EGP base authoritative; display-only conversion; missing/stale → EGP fallback; no compounding; estimates labelled; base never mutated. Manual admin rates work now; external provider stub not configured.
- **Files:** `backend/api/payments/fx.py`, `backend/api/payments/models.py` (ExchangeRate), `frontend/src/contexts/CurrencyContext.tsx`.
- **Current production behavior (verified live):** EGP base, USD/SAR/AED = fallback/unavailable (0 rates).
- **Missing work:** add manual rates (owner) to activate display conversion; external provider optional later.
- **Code work:** no. **Migration:** no. **Owner/legal action:** REQUIRES FX PROVIDER CONFIGURATION / admin rate entry.

### §20 — Owner decisions still required
- **Classification:** REQUIRES BUSINESS CONFIGURATION + REQUIRES LEGAL REVIEW
- **Current implementation:** placeholders present in seeded drafts (`[LEGAL ENTITY NAME REQUIRED]`, refund windows, retention periods, PCI scope, etc.).
- **Files:** seed migration bodies (`0002`, `0005`).
- **Missing work:** all owner/legal/business values. Must NOT be invented.
- **Code work:** no. **Migration:** no. **Owner/legal action:** yes (full list in master §20).

---

## B. End-to-end flow audit (master §D request)

| Flow | Classification | Wired end-to-end? | Key files | Note |
|---|---|---|---|---|
| Legal Center (`/legal` index) | IMPLEMENTED | Yes | `LegalCenter.tsx`, `CurrentPoliciesView` | Shows empty "being finalized" (0 published) — correct |
| Footer legal links | IMPLEMENTED | Yes | `Footer.tsx` | Navigate OK; detail pages not-available until publish |
| Signup legal links + consent | PARTIALLY | Links yes; acceptance not persisted (draft) | `Register.tsx`, `AcceptPolicyView` | Auto-works on Terms publish |
| Checkout legal links + acceptance | PARTIALLY | Gate + honest states yes; acceptance not persisted | `Checkout.tsx` | No `UserPolicyAcceptance` written at checkout |
| Cookie banner / preferences | IMPLEMENTED | Yes | `CookieConsentContext.tsx`, `CookieConsentBanner.tsx`, `Footer.tsx`, `lib/analytics.ts` | Analytics gated OFF until consent |
| Privacy Center / DSAR (user) | IMPLEMENTED | Yes (submit + track) | `PrivacyCenter.tsx`, `PrivacyRequest*` | correction/withdrawal types not in UI |
| DSAR admin processing | NOT IMPLEMENTED | No API/queue (Django admin only) | `admin.py` PrivacyRequestAdmin | No SLA/assignment automation, no processor hooks |
| Consent history | IMPLEMENTED | Yes | `ConsentRecord.superseded_at`, `ConsentView` | Full supersede history |
| Policy-version history | IMPLEMENTED | Yes (preserved) | `PolicyVersion` | No dated retirement/supersede link |
| Audit logs | PARTIALLY | Consent/DSAR-submit/publish only | `LegalAuditLog` | Acceptance + cookie changes not audited |
| Retention processing | NOT IMPLEMENTED | No enforcement job | `DataRetentionRule` (reference only) | No cron/command/deletion logic |
| EN/AR + RTL/LTR | PARTIALLY | Structure yes; AR legal text unreviewed | `i18n/*`, seed AR bodies | Browser RTL pass pending |
| Permissions / RBAC | PARTIALLY | Declared, not enforced | `FinancePermission` (`legal_publish`, `privacy_handle`) | Publishing gated only by Django `is_staff`; perms unwired |
| Payment / legal alignment | IMPLEMENTED (wording) / REQUIRES PAYMENT PROVIDER CONFIRMATION | Yes (honest) | `Checkout.tsx`, payment_terms draft | No fake success; provider manual-only |
| FX / legal alignment | IMPLEMENTED / REQUIRES FX PROVIDER CONFIGURATION | Yes | `fx.py`, payment_terms draft | EGP base, display-only, fallback |

---

## C. 13 policy-family audit

For each: policy_type exists (model), slug, EN draft, AR draft, versioning, publish/retire support, public route, current public API behavior, admin support, audit on publish, consent linkage, publication status, placeholders.

Common to ALL 13 (verified): policy_type in `POLICY_TYPES`; EN+AR draft seeded; versioning via `PolicyVersion`; publish/retire = admin status change (audited); public route `/legal/<slug>/` wired; **current public API behavior = 404 "No published version" (draft)**; admin via `PolicyVersionAdmin`; **publication status = DRAFT / published_count 0**; bodies carry `[REQUIRES LEGAL REVIEW]` + owner placeholders.

| # | Family | Slug | EN | AR | requires_acceptance | Consent linkage | Family-specific blocker |
|---|---|---|---|---|---|---|---|
| 1 | Terms of Service | `terms` | ✓ draft | ✓ draft | Yes | signup acceptance (on publish) | REQUIRES LEGAL REVIEW + entity/governing-law/venue/contact (BUSINESS) |
| 2 | Privacy Policy | `privacy` | ✓ draft | ✓ draft | No | signup acknowledge | REQUIRES LEGAL REVIEW (legal basis, age threshold, PDPL, privacy contact) |
| 3 | Cookie Policy | `cookies` | ✓ draft | ✓ draft | No | cookie consent | REQUIRES LEGAL REVIEW; cookie `policy_version` hardcoded until publish |
| 4 | Refund & Cancellation | `refund` | ✓ draft | ✓ draft | No | checkout link | REQUIRES BUSINESS CONFIGURATION (refund/cancellation/subscription/bundle windows) + legal |
| 5 | Payment Terms | `payment-terms` | ✓ draft | ✓ draft | No | checkout link | REQUIRES LEGAL REVIEW + REQUIRES PAYMENT PROVIDER CONFIRMATION (provider wording) |
| 6 | AI & Data Use | `ai-data-use` | ✓ draft | ✓ draft | No | ai_personalization consent | REQUIRES LEGAL REVIEW (AI retention/training/opt-out) |
| 7 | Acceptable Use | `acceptable-use` | ✓ draft | ✓ draft | No | — | REQUIRES LEGAL REVIEW |
| 8 | Data Retention | `data-retention` | ✓ draft | ✓ draft | No | — | REQUIRES BUSINESS CONFIGURATION (periods) + no enforcement job (NOT IMPLEMENTED) |
| 9 | Security & Data Protection | `security` | ✓ draft | ✓ draft | No | — | REQUIRES SECURITY REVIEW (PCI scope) + legal |
| 10 | Third-Party Services | `third-party` | ✓ draft | ✓ draft | No | Processor list | REQUIRES LEGAL REVIEW (DPA status) + processor inventory population |
| 11 | International Data Transfers | `international-transfers` | ✓ draft | ✓ draft | No | — | REQUIRES LEGAL REVIEW (transfer mechanisms, jurisdiction) |
| 12 | Business / Organization Terms | `business-terms` | ✓ draft | ✓ draft | Yes | — | REQUIRES LEGAL REVIEW (enterprise/controller-processor) |
| 13 | Government / Public-Sector Terms | `government-terms` | ✓ draft | ✓ draft | Yes | — | REQUIRES LEGAL REVIEW (public-sector/residency) |

All 13 policy_type rows and EN+AR drafts exist (no MISSING family). Audit logging on publish is present for all (admin `save_model`). None is published.

---

## D. Totals by classification (requirement-level, §§1–20 + flows + cross-cutting)

- IMPLEMENTED: §4 consent, §7 cookies, §10 publication safety, §12 footer, §17 secrets, + flows: Legal Center index, consent history, policy-version history (preserved), cookie end-to-end. Plus §3 (all 13 seeded) and §19 display layer.
- PARTIALLY IMPLEMENTED: §1 (fix pending deploy), §2 (routes vs content), §5 signup acceptance, §6 checkout acceptance, §8 DSAR (user only), §9 versioning (no reviewer/retirement/supersede link), §11 empty-state AR copy, §13 EN/AR (text unreviewed), §14 a11y, §15 admin lifecycle UX, §16 audit coverage.
- NOT IMPLEMENTED: DSAR admin processing API/queue, data-retention enforcement job, DSAR export/deletion processor hooks, RBAC enforcement of `legal_publish`/`privacy_handle`.
- REQUIRES LEGAL REVIEW: all 13 policy bodies (content) + AR legal text + §4 metadata questions.
- REQUIRES BUSINESS CONFIGURATION: refund/cancellation/subscription windows, retention periods, tax/VAT, enterprise rules, owner identity fields (§20).
- REQUIRES SECURITY REVIEW: PCI/payment-security scope (§3.9/§3.5), DSAR deletion/export execution, finance/legal RBAC.
- REQUIRES PAYMENT PROVIDER CONFIRMATION: Bank of Alexandria (§18) + payment_terms provider wording.
- REQUIRES FX PROVIDER CONFIGURATION: external live FX rates (§19) — manual admin rates available now.
- NOT APPLICABLE: none outright; §17 is satisfied for legal scope.

Approximate counts: IMPLEMENTED ≈ 10 requirement areas; PARTIALLY ≈ 12; NOT IMPLEMENTED ≈ 4; the remaining are owner/legal/business/security/provider gates layered on top.

---

## E. Highest-priority missing items (ranked)

1. **Deploy the §1 unpublished-vs-not-found UX hotfix** (`b69a3b0`) — smallest, already built; removes the user-facing "broken links" perception. Code done; needs PR/CI/merge/deploy.
2. **Publish approved policies (owner/legal)** — unblocks §2 content, §5 signup acceptance persistence, §6 checkout acceptance, and all 13 families becoming publicly visible. Gated on legal review + owner decisions (§20). No code.
3. **DSAR admin processing + RBAC enforcement** — NOT IMPLEMENTED: no staff queue/API, and `legal_publish`/`privacy_handle` perms are declared but unwired. Compliance-relevant. Requires code + REQUIRES SECURITY REVIEW.
4. **Data-retention enforcement** — NOT IMPLEMENTED (reference config only). Requires code + REQUIRES BUSINESS CONFIGURATION (periods).
5. **Persist signup/checkout acceptance to real published versions** — becomes relevant immediately after #2; small code wiring.
6. **Audit coverage gaps** — acceptance + cookie-preference changes not written to `LegalAuditLog`.

---

## F. Contradictions between master spec and current implementation

1. **§5 "do not record acceptance to unavailable content" vs reality:** current signup already AVOIDS this correctly — because no Terms is published, `acceptPolicy` silently no-ops. So the master's warning is satisfied, but the flip side is that NO acceptance is captured at all today (gap, not contradiction).
2. **§9 versioning fields:** master lists `reviewer`, `retirement date`, `superseded version`; implementation has only `created_by` and a `retired` status (no dated/linked supersede, no reviewer). Master itself says "preserve the current simpler model if refactoring is not required" — so this is an allowed simplification, not a hard contradiction.
3. **§15 "Policy publishing requires Legal/Admin permission, not generic finance access":** implementation declares `legal_publish`/`privacy_handle` under `payments.FinancePermission` and does NOT enforce them — publishing is gated only by Django `is_staff`. This is a genuine gap vs the spec's intent (RBAC declared in the finance app, unenforced).
4. **§16 audit events:** spec wants acceptance + deletion-execution audited; implementation audits consent/DSAR-submit/publish but not acceptance or (nonexistent) deletion execution.
5. **§11 Arabic empty-state copy:** spec gives a distinct per-policy AR sentence; implementation reuses the shared `legal.notPublished` AR text. Minor wording divergence, not a behavioral conflict.

No contradiction undermines the hard safety rules (§26): drafts are never public, nothing auto-publishes, EGP base is never mutated, no fake payment success, no invented provider/legal facts. All verified against code and live behavior.

---

## G. Is the current hotfix sufficient as-is?

**Yes — for its stated scope.** `fix/legal-footer-unpublished-ux` (`b69a3b0`) correctly and minimally resolves the §1 issue (distinguish unpublished-known from unknown slug) without exposing drafts, and aligns with the master's §1 direction and §26 rules. It does NOT, and is not intended to, address the larger items (publication, DSAR admin, retention, RBAC, acceptance persistence) — those are separate, owner-gated or code-gated workstreams catalogued above.

**Recommendation (consistent with master §27):** merge/deploy the hotfix after CI is green; treat everything else here as a backlog to be scheduled separately, with legal/owner actions sequenced before the code work that depends on published content. No gap discovered here changes the hotfix or requires altering it.
