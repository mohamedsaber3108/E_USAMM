# Legal & Owner Inputs Required — USAM Platform

Status: **AWAITING OWNER / LEGAL INPUT.** The platform's legal, privacy, and
consent machinery is built and working, but it currently ships **honest draft
placeholders** — not final legal text. Every value below is a decision only the
owner / legal counsel can make. **No values are invented here.**

Markers used in the code today (so you can find them):
- `[OWNER CONFIGURATION REQUIRED]` — a fact the owner must supply (entity, law).
- `[REQUIRES LEGAL REVIEW]` — draft text that counsel must review/replace.
- `requires_legal_review=True` / `dpa_status="requires_review"` — DB flags that
  gate placeholder content from being treated as final.

Each item lists **WHY** it's needed, **WHERE** it surfaces to users, and **WHICH
SYSTEM** field/location holds it.

Last updated: 2026-09-03

---

## How legal content flows (so inputs land in the right place)

- Policy text lives in `PolicyVersion` rows (per policy, per language EN/AR, per
  jurisdiction, per audience). Seeded drafts are flagged
  `requires_legal_review=True` and are **not** served as public canonical until
  explicitly published (see `AUDIT_2026-09/13_...` + policy publication task).
- Publishing = creating/approving a `PolicyVersion` with `status="published"`.
- Jurisdiction default is the literal code `"default"` (`JURISDICTION_DEFAULT`),
  used until a country-specific version exists.

---

## 1. Legal entity & registration

| # | Input | WHY | WHERE (user-facing) | WHICH SYSTEM |
|---|-------|-----|---------------------|--------------|
| 1.1 | Full legal entity name | Every policy must name the operator | Terms, Privacy, footer | Replaces `[OWNER CONFIGURATION REQUIRED]` in Terms/Privacy `PolicyVersion.body` (seed `0002`) |
| 1.2 | Commercial registration / company number | Legal identification, invoices | Terms, invoices | New published `PolicyVersion` text + invoice template |
| 1.3 | Tax registration number (TRN) | Required on tax invoices | Invoices/receipts | Invoice/receipt generation (commerce) |
| 1.4 | Registered business address | Legal notices, invoices | Terms, Privacy, invoices | `PolicyVersion.body` |
| 1.5 | Operating/trading name (if different) | Branding vs legal name | Site, receipts | Display config |

All `AWAITING OWNER INPUT`.

---

## 2. Contacts

| # | Input | WHY | WHERE | WHICH SYSTEM |
|---|-------|-----|-------|--------------|
| 2.1 | Privacy / data-protection contact email | DSAR + privacy inquiries routing | Privacy Policy, Privacy Center | Privacy Policy `PolicyVersion.body`; privacy-request workflow |
| 2.2 | Data Protection Officer (DPO) name/contact, **if required** | Legal requirement in some regimes | Privacy Policy | `PolicyVersion.body` — **REQUIRES LEGAL REVIEW** whether a DPO is mandatory |
| 2.3 | General support contact | User support | Terms, support UI | `PolicyVersion.body` + support config |
| 2.4 | Legal notices address/email | Service of legal notice | Terms | `PolicyVersion.body` |

All `AWAITING OWNER INPUT`.

---

## 3. Governing law & jurisdiction

| # | Input | WHY | WHERE | WHICH SYSTEM |
|---|-------|-----|-------|--------------|
| 3.1 | Governing law (country/state) | Determines enforceable terms | Terms | Replaces `Governing law: [OWNER CONFIGURATION REQUIRED]` in Terms `PolicyVersion.body` |
| 3.2 | Dispute resolution venue / arbitration | Where disputes are heard | Terms | `PolicyVersion.body` — **REQUIRES LEGAL REVIEW** |
| 3.3 | Jurisdiction code for jurisdiction-specific policies | Serve region-correct text | Policy resolution | `PolicyVersion.jurisdiction` (currently `"default"`) |

All `AWAITING OWNER / LEGAL INPUT`.

---

## 4. Refund, cancellation & subscription rules

The platform enforces only **hard technical invariants** today (order must be
paid; refund ≤ remaining amount). All **business windows and policy** are
`REQUIRES BUSINESS/LEGAL CONFIGURATION` (see `Refund.is_eligible()` docstring).

| # | Input | WHY | WHERE | WHICH SYSTEM |
|---|-------|-----|-------|--------------|
| 4.1 | Refund eligibility window (e.g. N days) | Decide if a refund is allowed | Refund Policy, checkout | Business rule feeding `Refund.is_eligible()`; Refund Policy `PolicyVersion` |
| 4.2 | Refund conditions (course started? % consumed?) | Fair, enforceable policy | Refund Policy | Same |
| 4.3 | Partial-refund policy | Whether partial refunds are offered | Refund Policy | `Refund` partial logic + policy text (also confirm BoA supports it) |
| 4.4 | Cancellation terms | User rights to cancel | Terms/Refund Policy | `PolicyVersion.body` |
| 4.5 | Subscription renewal terms (auto-renew, notice) | Legal requirement for recurring billing | Terms, Subscription UI | `BillingService` config + policy text |
| 4.6 | Subscription cancellation (end-of-period vs immediate) | User expectation + law | Terms | `BillingService` (supports both; owner picks default) + policy text |
| 4.7 | Grace period / dunning policy | Failed-payment handling | Terms | `BillingService` config + policy text |
| 4.8 | Free-trial terms (if offered) | Legal disclosure | Terms, Plan UI | `Plan.trial_days` + policy text |

All `AWAITING OWNER / LEGAL INPUT`.

---

## 5. Tax / VAT (Egypt)

| # | Input | WHY | WHERE | WHICH SYSTEM |
|---|-------|-----|-------|--------------|
| 5.1 | Is VAT charged? Rate(s)? | Correct pricing + invoices | Pricing, checkout, invoice | **REQUIRES TAX/LEGAL CONFIGURATION** — tax logic in commerce; not invented |
| 5.2 | Prices VAT-inclusive or exclusive? | Avoids mispricing | Pricing display | Pricing config (prices are EGP today; tax treatment unset) |
| 5.3 | Tax invoice format / mandatory fields (Egypt e-invoice?) | Legal compliance | Invoices | Invoice/receipt template |
| 5.4 | Tax treatment for non-resident buyers | Cross-border rules | Checkout | **REQUIRES TAX/LEGAL CONFIGURATION** |
| 5.5 | Tax registration number | Appears on invoices | Invoices | See 1.3 |

All `AWAITING OWNER / TAX ADVISOR INPUT`. The platform does **not** compute or
assume any tax rate.

---

## 6. Invoicing / receipts

| # | Input | WHY | WHERE | WHICH SYSTEM |
|---|-------|-----|-------|--------------|
| 6.1 | Required invoice fields + numbering scheme | Legal/tax validity | Invoices | Invoice generation; order `reference` already provides a stable id |
| 6.2 | Receipt language policy (EN/AR/both) | Bilingual compliance | Receipts | Receipt template (platform is bilingual) |
| 6.3 | Retention period for financial records | Legal retention | Internal | `DataRetentionRule` (`requires_legal_review=True`) |

`AWAITING OWNER / LEGAL INPUT`.

---

## 7. Minors / age

| # | Input | WHY | WHERE | WHICH SYSTEM |
|---|-------|-----|-------|--------------|
| 7.1 | Minimum age to use the platform | Child-data law (COPPA/GDPR-K/local) | Terms, signup | Signup gate + Terms `PolicyVersion.body` — **currently unset** |
| 7.2 | Parental consent flow required? | Legal requirement if minors allowed | Signup | **REQUIRES LEGAL REVIEW** — not built until policy decided |
| 7.3 | Age-verification method | Enforce the minimum age | Signup | Design decision pending 7.1 |

All `AWAITING OWNER / LEGAL INPUT`. **Do not launch to minors without legal
sign-off.**

---

## 8. Marketing & communications

| # | Input | WHY | WHERE | WHICH SYSTEM |
|---|-------|-----|-------|--------------|
| 8.1 | Confirm marketing is opt-in (not pre-checked) | Anti-spam / consent law | Signup, Privacy Center | Already built opt-in: `ConsentPurpose(marketing_email, optional=True)` default **withdrawn** (verified in Task 3) — owner to confirm policy |
| 8.2 | Marketing sender identity + unsubscribe | Legal email requirements | Emails | Email config + policy text |
| 8.3 | Lawful basis for processing | Privacy Policy requirement | Privacy Policy | `ConsentPurpose` + `PolicyVersion.body` |

`AWAITING OWNER / LEGAL CONFIRMATION`.

---

## 9. Data retention & processors

| # | Input | WHY | WHERE | WHICH SYSTEM |
|---|-------|-----|-------|--------------|
| 9.1 | Retention period per data category | Privacy compliance | Privacy Policy | `DataRetentionRule` rows (all `requires_legal_review=True`) |
| 9.2 | Deletion triggers | DSAR / lifecycle | Privacy Center | `DataRetentionRule.deletion_trigger` |
| 9.3 | Approved subprocessor list + DPA status | Transparency requirement | Privacy Policy, `/legal/processors/` | `Processor` rows (`dpa_status="requires_review"` by default) |
| 9.4 | Cross-border transfer basis (e.g. AWS region) | Transfer law | Privacy Policy | `Processor.processing_regions` + policy text |

All `AWAITING OWNER / LEGAL INPUT`.

---

## 10. Arabic legal text approval

| # | Input | WHY | WHERE | WHICH SYSTEM |
|---|-------|-----|-------|--------------|
| 10.1 | Legal review of **Arabic** policy versions | Both EN + AR are user-facing; AR must be legally equivalent, not machine-translated | Legal Center (AR) | Each AR `PolicyVersion` (`language="ar"`, `requires_legal_review=True`) |
| 10.2 | Which language governs on conflict | Resolve EN/AR discrepancies | Terms | `PolicyVersion.body` — **REQUIRES LEGAL REVIEW** |

All `AWAITING LEGAL INPUT`. **Do not publish AR policies from machine
translation without counsel sign-off.**

---

## 11. Publication checklist (per policy)

For each policy (Terms, Privacy, Cookie, Refund, Acceptable Use, AI & Data Use,
Data Retention, Security, Third-Party):

- [ ] Owner facts filled (§1–§3) — no `[OWNER CONFIGURATION REQUIRED]` left.
- [ ] Counsel reviewed EN text; `requires_legal_review` cleared.
- [ ] Counsel reviewed AR text; `requires_legal_review` cleared.
- [ ] `PolicyVersion.status` set to `published` with an `effective_date`.
- [ ] If a material change to an existing policy: set `material_change=True` +
      `requires_reacceptance=True` so users re-accept.

Until these are done, the Legal Center correctly shows the "not yet published"
state to the public (built in the policy-publication task).

---

## 12. Sign-off

| Area | Owner | Counsel | Date |
|------|-------|---------|------|
| Entity & contacts | | | |
| Governing law | | | |
| Refund/subscription | | | |
| Tax/VAT | | | |
| Minors | | | |
| Retention/processors | | | |
| Arabic approval | | | |
