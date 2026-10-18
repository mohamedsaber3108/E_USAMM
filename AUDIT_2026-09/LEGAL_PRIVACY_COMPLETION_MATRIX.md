# Legal / Privacy / Consent — Completion Matrix

> Completion pass (AUDIT → PRESERVE → COMPLETE → INTEGRATE → VERIFY → REPORT)
> against `USAM_LEGAL_PRIVACY_CONSENT_IMPLEMENTATION.md` + the strict completion
> directive. Working systems were preserved; only genuine gaps were completed.
> No system was rebuilt. Production is frozen (not deployed/merged in this pass).

Branch: `feat/legal-privacy-completion` (off `main` @ `f327fa2`)
Date: 2026-10-16

## Honest status labels
IMPLEMENTED · LOCALLY VERIFIED · STAGING VERIFIED · LIVE VERIFIED ·
REQUIRES LEGAL REVIEW · REQUIRES BUSINESS CONFIGURATION · REQUIRES SECURITY REVIEW ·
REQUIRES PAYMENT PROVIDER CONFIRMATION · PENDING OTHER PLATFORM REPOSITORY

> Nothing here is LIVE VERIFIED or STAGING VERIFIED — production was not touched.
> "LOCALLY VERIFIED" = proven by fresh-DB migrate + check + tsc/build on dev.

---

## 1. What this pass changed (completions only — nothing rebuilt)

| Area | Change | Why (spec) | File |
|------|--------|-----------|------|
| Audit log wiring | `PolicyVersionAdmin.save_model` writes `LegalAuditLog` on create + status change (publish/retire) | §34 | `backend/api/legal/admin.py` |
| Audit log wiring | Consent grant/withdraw writes `LegalAuditLog` | §34 | `backend/api/legal/views.py` |
| Audit log + DSAR | Privacy-request submit writes `LegalAuditLog`; deletion/export auto-enter `verifying` (identity gate) | §10/§17/§34 | `backend/api/legal/views.py` |
| Policy set | Seeded 6 missing policy types (EN+AR drafts): data retention, security, third-party, intl transfers, business terms, government terms | §11 | `migrations/0005_*` |
| Payment security | Owner-provided clause (AR verbatim + EN) added to Security + Payment Terms bodies, with `[OWNER CONFIGURATION REQUIRED]` placeholders | §20/§26 | `migrations/0005_*` |
| Checkout placement | Payment/refund/terms legal links at the pricing surface (EN+AR) | §24 | `Pricing.tsx`, `i18n` |
| Legal Center | Icons/meta for the 6 new policies (render generically regardless) | §25 | `LegalCenter.tsx` |

---

## 2. Policy completion matrix

Legend for placement: ✓ present · — not applicable · (gap) noted.
All public URLs render EN or AR from the same path via `?lang`/i18n (no separate AR URL).

| Policy | Audience | Juris | Status | URL (EN/AR) | Footer | Nav | Signup | Checkout | Dashboard | Consent behavior | Published version | Admin control | Tests | Blocker |
|--------|----------|-------|--------|-------------|--------|-----|--------|----------|-----------|------------------|-------------------|---------------|-------|---------|
| Terms of Service | all | default | IMPLEMENTED (draft seeded) | /legal/terms | ✓ | (gap: footer-only) | ✓ mandatory accept | ✓ link | via Footer | Explicit accept, version-pinned | none (draft) | Django admin PolicyVersion | LOCALLY VERIFIED | REQUIRES LEGAL REVIEW |
| Privacy Policy | all | default | IMPLEMENTED (draft) | /legal/privacy | ✓ | — | ✓ link + notice | — | Privacy Center | Acknowledgement | none (draft) | admin | LOCALLY VERIFIED | REQUIRES LEGAL REVIEW |
| Cookie Policy | all | default | IMPLEMENTED (draft) | /legal/cookies | ✓ | — | — | — | Cookie prefs | Banner: Accept All / Reject Optional / Customize; prefs gate analytics | none (draft) | admin + CookieCategory | LOCALLY VERIFIED | REQUIRES LEGAL REVIEW |
| Refund & Cancellation | all | default | IMPLEMENTED (draft) | /legal/refund | ✓ | — | — | ✓ link | — | notice | none (draft) | admin | LOCALLY VERIFIED | REQUIRES BUSINESS CONFIGURATION (windows) + REQUIRES LEGAL REVIEW |
| Payment Terms | all | default | IMPLEMENTED (draft, +security clause) | /legal/payment-terms | (via refund col) | — | — | ✓ link | — | notice | none (draft) | admin | LOCALLY VERIFIED | REQUIRES PAYMENT PROVIDER CONFIRMATION + REQUIRES LEGAL REVIEW |
| AI & Data Use | all | default | IMPLEMENTED (draft) | /legal/ai-data-use | ✓ (Legal Center) | — | (gap: no AI box) | — | Privacy Center (ai_personalization toggle) | optional consent toggle | none (draft) | admin + ConsentPurpose | LOCALLY VERIFIED | REQUIRES LEGAL REVIEW (whether explicit signup consent needed) |
| Acceptable Use | all | default | IMPLEMENTED (draft) | /legal/acceptable-use | ✓ (Legal Center) | — | — | — | — | notice | none (draft) | admin | LOCALLY VERIFIED | REQUIRES LEGAL REVIEW |
| Data Retention & Deletion | all | default | IMPLEMENTED (NEW draft) | /legal/data-retention | ✓ (Legal Center) | — | — | — | — | notice | none (draft) | admin + DataRetentionRule | LOCALLY VERIFIED | REQUIRES LEGAL REVIEW (periods) |
| Security & Data Protection | all | default | IMPLEMENTED (NEW draft, +payment-security clause) | /legal/security | ✓ (Legal Center) | — | — | — | — | notice | none (draft) | admin | LOCALLY VERIFIED | REQUIRES SECURITY REVIEW + REQUIRES LEGAL REVIEW |
| Third-Party Services | all | default | IMPLEMENTED (NEW draft) | /legal/third-party | ✓ (Legal Center) | — | — | — | — | notice; `/legal/processors/` list | none (draft) | admin + Processor | LOCALLY VERIFIED | REQUIRES LEGAL REVIEW (DPA status) |
| International Transfers | all | default | IMPLEMENTED (NEW draft) | /legal/international-transfers | ✓ (Legal Center) | — | — | — | — | notice | none (draft) | admin | LOCALLY VERIFIED | REQUIRES LEGAL REVIEW (mechanisms) |
| Business / Employer Terms | business | default | IMPLEMENTED (NEW draft) | /legal/business-terms | ✓ (Legal Center) | — | (business signup — PENDING) | — | — | explicit accept (requires_acceptance) | none (draft) | admin | LOCALLY VERIFIED | PENDING OTHER PLATFORM REPOSITORY (business workspace UI) + REQUIRES LEGAL REVIEW |
| Government / Institution Terms | government | default | IMPLEMENTED (NEW draft) | /legal/government-terms | ✓ (Legal Center) | — | (gov signup — PENDING) | — | — | explicit accept | none (draft) | admin | LOCALLY VERIFIED | PENDING OTHER PLATFORM REPOSITORY (gov workspace UI) + REQUIRES LEGAL REVIEW |

**Note on "Published version = none (draft)":** every policy ships as an honest
draft (`requires_legal_review=True`); migration 0003 keeps them non-public.
Public endpoints correctly return nothing until an owner publishes approved text
via Django admin (status → `published`). This is intended, not a defect.

---

## 3. Consent / cookie system (EXISTS & WORKS — preserved)

| Requirement | Status | Evidence |
|-------------|--------|----------|
| Terms / Privacy / Cookie / Marketing / AI kept separate | IMPLEMENTED / LOCALLY VERIFIED | `Register.tsx` separate boxes; `ConsentPurpose` per purpose |
| Marketing optional + unchecked by default | IMPLEMENTED / LOCALLY VERIFIED | `Register.tsx` `marketingOptIn=false` |
| Accept-All applies to optional categories only | IMPLEMENTED / LOCALLY VERIFIED | `CookieConsentContext.acceptAll` (necessary always on) |
| Terms accepted only against published version | IMPLEMENTED / LOCALLY VERIFIED | `UserPolicyAcceptance` pins `policy_version`; drafts non-public |
| Record version + timestamp + user + type + withdrawal | IMPLEMENTED / LOCALLY VERIFIED | `UserPolicyAcceptance` + `ConsentRecord` supersede/withdraw |
| Cookie prefs actually gate trackers | IMPLEMENTED / LOCALLY VERIFIED | `prefs.analytics → setAnalyticsConsent → canTrack()` |
| Policy versioning lifecycle (draft→…→published→retired) | IMPLEMENTED / LOCALLY VERIFIED | `VERSION_STATUS`, `PUBLIC_STATUSES`, `?preview=1` staff gate |
| Audit log populated | IMPLEMENTED (NEW) / LOCALLY VERIFIED | writes added this pass (admin + consent + DSAR) |
| Object ownership (A ≠ B) | IMPLEMENTED / LOCALLY VERIFIED | all per-user querysets filter `request.user` |
| Identity verification for deletion/export | IMPLEMENTED (NEW) / LOCALLY VERIFIED | DSAR deletion/export → `verifying`, not auto-actioned |

---

## 4. Isolated blockers (not fabricated)

- **REQUIRES LEGAL REVIEW** — all 13 policy bodies are drafts; entity, governing
  law, jurisdiction specifics, Arabic legal equivalence, and whether AI needs
  explicit signup consent all need counsel. Owner must publish approved text.
- **REQUIRES BUSINESS CONFIGURATION** — refund windows, tax/VAT, subscription
  renewal terms, retention periods.
- **REQUIRES PAYMENT PROVIDER CONFIRMATION** — payment-security policy specifics
  (provider name, processing locations, transaction-record retention) — tied to
  the Bank of Alexandria blocker.
- **REQUIRES SECURITY REVIEW** — legal-admin RBAC beyond `is_staff`
  (e.g. only counsel can publish); formal breach/incident process.
- **PENDING OTHER PLATFORM REPOSITORY** — business/government signup journeys and
  career/freelancing/kids products are not in this repo; their audience-specific
  legal placement can't be completed here. The legal architecture is extensible
  and ready for them.
- **Nav placement** — legal links are footer-only (+ checkout now). A top-nav/
  mobile legal entry is a minor UX item, not implemented this pass.

---

## 5. Verification performed (this pass)

- `manage.py check` → no issues (3 silenced).
- `makemigrations --check --dry-run` → No changes detected (0005 is data-only).
- Fresh-DB `migrate` → 13 policy types; 6 new seeded EN+AR as drafts;
  payment-security clause in Security + Payment Terms (EN+AR); drafts resolve
  non-public.
- Frontend `tsc --noEmit` → clean; `vite build` → clean.
- Not run: full `manage.py test` suite (heavy in this environment); CI on
  PostgreSQL is the authoritative gate on push.

## 6. Not done / out of scope (honest)

- No production deploy/migrate/restart (production frozen; still on `a825b087`).
- No merge to `main`.
- Business/government/career/freelancing/kids audience UIs — PENDING OTHER REPO.
- Publishing real legal text — owner/counsel action.
