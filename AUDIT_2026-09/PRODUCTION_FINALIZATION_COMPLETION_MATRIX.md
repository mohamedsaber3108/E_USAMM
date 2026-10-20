# Production Finalization — Completion Matrix

**Companion to:** `AUDIT_2026-09/PRODUCTION_FINALIZATION_AUDIT.md`
**Repo state:** `origin/main` = `a147742b990034b58a9bcffa31ff6a6a7272b90d`; hotfix `b69a3b0` NOT yet in main.
**Legal direction:** Option A (neutral finished-product UX; no draft bodies; no publication; no invented facts).

## Classifications
COMPLETE · FIXABLE_IN_CODE · BLOCKED_EXTERNAL_DEPENDENCY · BLOCKED_OWNER_INFORMATION · BLOCKED_LEGAL_INPUT · INTERNAL_ONLY_NO_ACTION

---

## Site-wide items

| # | Item | File / key | Public? | Classification | Hotfix overlap | Code | Mig/Config/Admin | Owner/Legal |
|---|---|---|---|---|---|---|---|---|
| 1.1 | "being finalized / will be published" index empty state | `i18n legal.notPublished` (EN+AR), `LegalCenter.tsx` LegalIndex | Yes | FIXABLE_IN_CODE | HIGH | yes (copy) | no | no |
| 1.2 | public "working draft / legal review" banner | `i18n legal.draftNotice`, `LegalCenter.tsx` PolicyView | Conditional | FIXABLE_IN_CODE | HIGH | yes (remove public banner; keep flag internal) | no | no |
| 1.3 | Legal subtitle "drafts…pending legal review" | `i18n legal.subtitle` (EN+AR) | Yes | FIXABLE_IN_CODE | MEDIUM | yes (copy) | no | no |
| 1.4 | valid-unpublished policy shows "not found" / (hotfix) "being finalized" | `LegalCenter.tsx` PolicyView, `legal.notFound`/`legal.notPublished` | Yes | FIXABLE_IN_CODE (reconcile w/ hotfix) | DIRECT CONFLICT | yes (new neutral key) | no | no |
| 2.1 | Profile OAuth "coming soon" | `Profile.tsx`, `profile.oauthComingSoon`/`comingSoon` | Yes | FIXABLE_IN_CODE (remove stub section) | none | yes | no | no |
| 2.2 | Simulations "Coming Soon" button | `Simulations.tsx`, `sim.comingSoon` | Yes | FIXABLE_IN_CODE (neutral/hide) + content | none | yes | content seed (owner) | content |
| 2.3 | Simulations API "coming soon" string | `simulations/views.py` | Yes | FIXABLE_IN_CODE (neutral copy) | none | yes | no | no |
| 3.1 | Features "Beta"/"Limited" badges + limitation notes | `featureCatalog.ts`, `Features.tsx`, `features.status.*` | Yes | FIXABLE_IN_CODE + per-feature review | none | yes | no | owner (which features are launch-complete) |
| 4.1 | Checkout honest pending / provider-unavailable | `Checkout.tsx`, `checkout.pendingProvider/providerUnavailable` | Yes | INTERNAL_ONLY_NO_ACTION (keep; honest payment state) | none | optional copy | no | external (provider) |
| 5.1 | Provider/FX stubs: NotImplementedError / 501 / "REQUIRES …" | `gateways.py`, `payments/views.py`, `fx.py` | Partial (mapped to 4.1) | INTERNAL_ONLY_NO_ACTION | none | no | no | external |
| 6.1 | `placeholder=` input hints | multiple form pages | Yes (hints) | INTERNAL_ONLY_NO_ACTION (false positive) | none | no | no | no |
| 6.2a | analytics hardcoded zero "courses_progress" placeholder | `analytics/views.py` | Maybe | FIXABLE_IN_CODE (verify render; no fake data) | none | yes (investigate) | no | no |
| 6.2b | ai_coach stub "placeholder" AI response | `ai_coach/views.py` | Maybe | FIXABLE_IN_CODE or BLOCKED_EXTERNAL (if needs AI svc) | none | investigate | possibly AI config | no |
| 6.3 | TODO/FIXME source comments | `gateways.py` etc. | No | INTERNAL_ONLY_NO_ACTION | none | no | no | no |
| 6.4 | `/masar` showcase ("demo" docstring) | `MasarShowcase.tsx` | Yes (route) | FIXABLE_IN_CODE (verify it's a real page, not dev showcase) | none | investigate | no | no |
| 8 | SEO/structured data lifecycle terms | `SEO.tsx`, i18n seo* | Yes | COMPLETE (none found); verify robots/sitemap excludes admin | none | verify | no | no |
| 9 | Transient "loading/submitting/جاري…" | i18n many | Yes | INTERNAL_ONLY_NO_ACTION (false positive) | none | no | no | no |

---

## 13 policy families (special legal rule)

All share: policy_type exists ✓ · public route `/legal/<slug>` wired ✓ · versioning ✓ · admin support ✓ · audit-on-publish ✓ · **published version = NONE** · **public API = empty/404 today** · bodies carry `[LEGAL REVIEW REQUIRED]` + owner placeholders. **Do not publish; do not expose.**

| # | Family | Slug | EN draft | AR draft | Published | Consent link | Classification | Missing owner/legal facts |
|---|---|---|---|---|---|---|---|---|
| 1 | Terms of Service | `terms` | ✓ | ✓ | ✗ | signup | BLOCKED_LEGAL_INPUT + BLOCKED_OWNER_INFORMATION | legal entity, registered address, governing law, dispute venue, support email |
| 2 | Privacy Policy | `privacy` | ✓ | ✓ | ✗ | signup ack | BLOCKED_LEGAL_INPUT | legal basis, age threshold, PDPL/jurisdiction, privacy contact |
| 3 | Cookie Policy | `cookies` | ✓ | ✓ | ✗ | cookie consent | BLOCKED_LEGAL_INPUT | cookie durations/vendors confirmation |
| 4 | Refund & Cancellation | `refund` | ✓ | ✓ | ✗ | checkout | BLOCKED_OWNER_INFORMATION + BLOCKED_LEGAL_INPUT | refund/cancellation/subscription/bundle windows |
| 5 | Payment Terms | `payment-terms` | ✓ | ✓ | ✗ | checkout | BLOCKED_LEGAL_INPUT + BLOCKED_EXTERNAL_DEPENDENCY | provider wording (Bank of Alexandria), tax/VAT |
| 6 | AI & Data Use | `ai-data-use` | ✓ | ✓ | ✗ | ai_personalization | BLOCKED_LEGAL_INPUT | AI retention/training/opt-out facts |
| 7 | Acceptable Use | `acceptable-use` | ✓ | ✓ | ✗ | — | BLOCKED_LEGAL_INPUT | enforcement/appeal specifics |
| 8 | Data Retention | `data-retention` | ✓ | ✓ | ✗ | — | BLOCKED_OWNER_INFORMATION + BLOCKED_LEGAL_INPUT | retention periods; also no enforcement job (feature gap) |
| 9 | Security & Data Protection | `security` | ✓ | ✓ | ✗ | — | BLOCKED_OWNER_INFORMATION (PCI scope) + BLOCKED_LEGAL_INPUT | PCI/SAQ scope, security claims |
| 10 | Third-Party Services | `third-party` | ✓ | ✓ | ✗ | processor list | BLOCKED_LEGAL_INPUT | real processor inventory + DPA status |
| 11 | International Data Transfers | `international-transfers` | ✓ | ✓ | ✗ | — | BLOCKED_LEGAL_INPUT | transfer mechanisms, jurisdictions |
| 12 | Business / Organization Terms | `business-terms` | ✓ | ✓ | ✗ | — | BLOCKED_LEGAL_INPUT | enterprise/controller-processor terms |
| 13 | Government / Public-Sector Terms | `government-terms` | ✓ | ✓ | ✗ | — | BLOCKED_LEGAL_INPUT | public-sector/residency terms |

**Public UX for all 13 (Option A):** valid route, no published version → neutral "This document is currently unavailable." + Back to Legal & Privacy Center; invalid slug → normal not-found. Never render draft body, placeholders, or review wording.

---

## Totals by classification

- **COMPLETE:** SEO lifecycle wording (none found; robots/sitemap check pending) — 1 area.
- **FIXABLE_IN_CODE (now, from existing code/data):** 1.1, 1.2, 1.3, 1.4 (reconciled w/ hotfix), 2.1, 2.2 (copy/visibility), 2.3, 3.1 (badges), 6.2a, 6.2b (pending investigation), 6.4 (verify) — ~11 items. These remove public dev/review wording and dead/stub UI without inventing facts.
- **INTERNAL_ONLY_NO_ACTION:** 4.1 (honest payment state), 5.1 (provider/FX stubs + 501), 6.1 (input placeholders), 6.3 (source TODOs), 9 (transient states), plus all backend status machines/audit/DSAR states — keep.
- **BLOCKED_EXTERNAL_DEPENDENCY:** Bank of Alexandria (7.1 / family 5), external FX provider (7.2), possibly ai_coach AI service (6.2b).
- **BLOCKED_OWNER_INFORMATION:** refund/retention windows, PCI scope, which features are launch-complete (3.1), tax/VAT, entity/registration (families 1,4,8,9).
- **BLOCKED_LEGAL_INPUT:** all 13 policy bodies' approved content (families 1–13).

## Highest-priority public-facing problems (ranked)
1. **Legal Center lifecycle wording** (1.1–1.4) — most visible, directly violates the core rule, and conflicts with the pending hotfix's copy. Must be reconciled into one neutral legal-UX change.
2. **Profile OAuth "coming soon"** (2.1) — dead stub section with lifecycle wording.
3. **Features "Beta/Limited" badges** (3.1) — public lifecycle labels on the marketing features page.
4. **Simulations "Coming Soon"** (2.2/2.3) — per-item lifecycle wording.
5. **Analytics/ai_coach stubs** (6.2) — verify no fake data reaches users.

## Items genuinely fixable in code now (no external/owner/legal input)
- 1.1, 1.2, 1.3 (neutral legal copy; remove public draft banner/subtitle)
- 1.4 (reconcile with hotfix → neutral "currently unavailable")
- 2.1 (remove OAuth-coming-soon stub section)
- 2.3 (neutral simulations API string)
- 3.1 badges (remove public Beta/Limited labels; per-feature promote/remove decision needs owner input for the "which are complete" call, but removing the lifecycle label itself is code-only)
- 6.4 verification; 6.2 investigation + neutral-empty/real-data fix

## Items blocked (NOT code-fixable)
- All 13 legal policy bodies → BLOCKED_LEGAL_INPUT / BLOCKED_OWNER_INFORMATION.
- Bank of Alexandria payment → BLOCKED_EXTERNAL_DEPENDENCY.
- External FX rates → BLOCKED_EXTERNAL_DEPENDENCY (manual rates available via admin).
- Refund/retention/PCI/tax/entity facts → BLOCKED_OWNER_INFORMATION.

## Overlap risk with pending hotfix
- **DIRECT:** 1.4 (hotfix changes the exact branch + uses `legal.notPublished`, which Option A forbids). **HIGH:** 1.1, 1.2 (same file). **MEDIUM:** 1.3 (same i18n block).
- **Mitigation:** reconcile the hotfix and the legal-finalization into a single consistent change. Either (a) get the hotfix into `main` first, then build finalization on top and adjust its copy to neutral; or (b) supersede the hotfix with the finalization change (which fully covers the hotfix's intent with neutral copy) — decided explicitly with the owner, not silently.

## Recommended implementation order (Phase 1+, after approval)
1. **Reconcile legal UX first** (resolve the hotfix overlap): decide (a) merge hotfix then layer neutral copy, or (b) single superseding change. Implement neutral `legal.*` copy (1.1–1.4), remove public draft banner/subtitle, add neutral "currently unavailable" key (EN+AR). No drafts exposed.
2. **Remove dead/stub public lifecycle UI:** Profile OAuth section (2.1), Features Beta/Limited badges (3.1), Simulations "Coming Soon" → neutral/hidden (2.2/2.3).
3. **Investigate + fix stub data:** analytics zero-progress (6.2a), ai_coach reply (6.2b), `/masar` route nature (6.4) — connect to real data or neutral empty state; never fake data.
4. **Verify SEO/robots** excludes admin/private routes (8).
5. **Quality gates:** tsc, frontend tests, vite build, Django check, makemigrations --check, migrate --plan (expect no new migrations — this work is copy/UI only).
6. **Record all BLOCKED items** (legal/owner/external) in these documents; never surface them as public dev banners.

No implementation performed yet. Awaiting approval to begin Phase 1.
