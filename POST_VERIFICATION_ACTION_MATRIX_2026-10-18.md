# Post-Verification Action Matrix — E-USAM (2026-10-18)

Companion to `LIVE_BROWSER_VERIFICATION_2026-10-18.md`.
Decision document only. No code, DB, admin, policy, FX-rate, or payment-provider
change is authorized by this file. Release SHA stays `fb97b14`.

Current status (unchanged until browser verification completes):
- **SERVER / API = LIVE VERIFIED**
- **BROWSER / VISUAL / INTERACTION = NOT YET VERIFIED**
- **Overall = PARTIALLY VERIFIED**

---

## 1. If ALL 43 browser checks PASS → upgrade criteria

No code or deploy changes are involved; this is a status upgrade only.
Upgrade **BROWSER/VISUAL/INTERACTION** to **LIVE VERIFIED** only when every one of
these holds:

- All 43 rows marked **PASS** (zero FAIL, zero BLOCKED). NOT APPLICABLE is allowed
  **only** for the pre-identified rows: **4.5** (FX estimate label — no rate configured yet).
  Any other NOT APPLICABLE must be justified in the Notes before it counts as upgrade-eligible.
- The three intended-state rows confirmed as expected (not false PASS):
  - **2.12** legal: public pages show no draft policy content (empty/"not available").
  - **4.3 / 4.4** FX: non-EGP shows EGP fallback, no fabricated converted number.
  - **5.6 / 5.7** checkout: paid flow ends in honest pending; no success screen.
- Verified in both a desktop and a mobile width, and in both AR (RTL) and EN (LTR).
- Tested against the live new build (hard-refresh; not a cached bundle).

On meeting all of the above:
- Update `PRODUCTION_RELEASE_2026-10-18.md` §21 to **LIVE VERIFIED** (server/API +
  browser/visual/interaction), citing this checklist as evidence.
- No SHA change, no redeploy, no restart. Release remains `fb97b14`.

## 2. If a browser check FAILS → classify (do NOT auto-fix)

For each FAIL, record: item #, what was observed, classification, and fix surface.
Classification keys and the typical fix surface:

| Class | Typical items | Code or Config? |
|-------|---------------|-----------------|
| **FRONTEND BUG** | layout/overflow, broken menu, dead link, wrong routing (1.6–1.11, 1.13, 6.x) | CODE (frontend) |
| **TRANSLATION BUG** | raw keys, missing/incorrect AR/EN strings (1.12, AR/EN labels) | CODE (i18n `en.json`/`ar.json`) — occasionally content |
| **LEGAL DISPLAY BUG** | legal page errors, OR draft text leaking publicly (2.1–2.12) | CODE if rendering/leak; CONFIG/owner if "empty" is actually correct |
| **FX DISPLAY BUG** | selector missing, fake conversion w/o rate, base mutated/compounds (4.1–4.6) | CODE (frontend/`CurrencyContext` or `fx` serialization) |
| **CHECKOUT BUG** | paid silently enrolls, no acceptance gate, fake success, missing legal links (5.1–5.7) | CODE (frontend/backend checkout) |
| **RESPONSIVE BUG** | overflow/clipping/scroll at mobile width, RTL side errors (6.1–6.5) | CODE (frontend CSS/layout) |

Rules:
- **Do not fix automatically.** Each FAIL becomes a scoped follow-up ticket with the
  classification above; fixes go through branch → PR → CI → review → the same
  INSPECT→BACKUP→VERIFY→DEPLOY pipeline. No hotfix straight to production.
- A FAIL that is actually an **intended state** (e.g., legal page "empty" because
  unpublished) is **not** a bug — re-mark as PASS with a note, don't open a ticket.
- Severity guide: 2.12 (draft leak), 5.3 (silent paid enroll), 5.7 (fake success),
  4.6 (base mutation) are **release-blocking** if they FAIL — they violate core
  product/compliance guarantees. Others are prioritized but non-blocking.

## 3. If a check is BLOCKED → record dependency (do NOT treat as PASS)

A BLOCKED item is unverifiable until a dependency is satisfied. It is **never**
counted as PASS and **blocks** the LIVE VERIFIED upgrade in §1.

Likely BLOCKED cases and their exact dependency:
- **FX estimate label (4.5)** — BLOCKED on a configured manual FX rate. Until a rate
  exists, labelling of a converted estimate cannot be observed. (This one is pre-marked
  NOT APPLICABLE in §1; treat as BLOCKED only if you attempt it before rates exist.)
- **Checkout "proceed to payment" with a real gateway** — BLOCKED on
  REQUIRES PAYMENT PROVIDER CONFIRMATION. Only the honest pending state (5.6/5.7) is
  verifiable now; a real payment success path cannot and must not be tested.
- **Published legal page content (2.2–2.6 showing real text)** — BLOCKED on
  REQUIRES LEGAL REVIEW. Only the unpublished/empty state (2.12) is verifiable now.
- **Admin price display (3.5)** — BLOCKED if you lack admin access in the browser;
  record as BLOCKED (not PASS), note the access dependency.

For each BLOCKED item: state the dependency, who/what resolves it, and that it must
be re-verified after resolution before the overall verdict can reach LIVE VERIFIED.

## 4. Remaining owner actions (separated by gate)

These are intentionally **not** done in this release. Each is an owner decision,
performed later through the proper channel, then re-verified.

### REQUIRES LEGAL REVIEW
- Legally review and approve the content of each policy version.
- Publish **approved** policy versions only (admin status → published), one at a time.
- Re-run legal checklist items 2.1–2.12 after publishing (now expecting real content).
- Do not bulk-publish; do not publish unreviewed drafts.

### REQUIRES FX PROVIDER CONFIGURATION
- Configure manual/admin FX rates first (admin `ExchangeRate` rows).
- Verify display-only conversion live (rate shows, amount converts, EGP base unchanged,
  estimate clearly labelled) — this unblocks checklist item 4.5.
- External/live FX provider can be connected later via the existing provider
  abstraction (`FX_PROVIDER=external`) once approved — no change needed now.

### REQUIRES PAYMENT PROVIDER CONFIRMATION
- Obtain Bank of Alexandria official documentation.
- Obtain sandbox credentials / configuration.
- Confirm webhook, signature, 3DS, and refund semantics from official docs.
- No invented implementation; the adapter stays scaffold-only until confirmed.
- Providers remain `manual` (honest pending) until this is complete.

### REQUIRES BUSINESS CONFIGURATION
- Refund / cancellation windows.
- Tax / VAT decisions.
- Data retention periods.

### REQUIRES SECURITY REVIEW
- Payment security / PCI scope (SAQ level).
- Legal/finance RBAC review (FinancePermission, admin finance access).

## 5. Preserved rollback materials & release evidence (do not delete)

On the production host:
- **Code rollback:** `git reset --hard a825b087004c069cb61f4fecaf05cb9a6fbe7536`
  (recorded in `~/eusam_rollback_sha.txt`).
- **DB backup:** `~/eusam_db_backup_20261018_222311.dump` (custom format, 26 MB, TOC 1229).
- **Frontend docroot backup:** `~/eusam_www_backup_20261018_223457.tgz` (912K).
- **Preserved pre-existing prod-local files:** `~/eusam_preexisting_20261018_221921/`
  (2 users-migration files byte-identical to main; 5 stray artifacts — nothing deleted).

In the repo:
- `PRODUCTION_RELEASE_2026-10-18.md` — release evidence/report.
- `LIVE_BROWSER_VERIFICATION_2026-10-18.md` — the 43-item checklist.
- `POST_VERIFICATION_ACTION_MATRIX_2026-10-18.md` — this file.

Keep all of the above until the next verified release supersedes them.

---

**STOP.** No action is taken from this matrix without a separate, explicit decision.
Production remains unchanged at `fb97b14`: policies unpublished, no FX rates,
providers manual-only.
