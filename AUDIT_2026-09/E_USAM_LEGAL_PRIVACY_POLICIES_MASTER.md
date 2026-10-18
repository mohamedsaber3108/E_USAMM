# E-USAM Legal, Privacy, Consent & Policy Completion Master File

**Status:** Implementation + legal-content completion specification
**Production baseline observed:** `fb97b14`
**Current live state:** policies exist as drafts; public current-policy endpoint exposes no published policy content
**Purpose:** fix the misleading legal-page behavior, complete all required policy families, and provide a safe publication workflow without exposing draft text.

> **Important:** This document is an implementation and drafting framework, not legal advice. Every policy marked `[LEGAL REVIEW REQUIRED]` must be reviewed and approved by qualified counsel / the business owner before publication.

## 1. Immediate Production Issue

The public Legal & Privacy Center correctly shows that policies are being finalized, but valid policy routes such as `/legal/terms`, `/legal/privacy`, and `/legal/refund` currently show "This policy could not be found."

That is misleading because the policy record exists; it simply has no published version yet.

Correct behavior:

- Known policy + no published version → show "This policy is being finalized and will be published here shortly." Never expose draft content.
- Unknown policy slug → show "This policy could not be found."
- Published policy → render only the latest active published version for the requested language.
- Always provide "Back to Legal & Privacy Center."

The prepared safe hotfix is the correct direction:

- Branch: `fix/legal-footer-unpublished-ux`
- Commit: `b69a3b08916ccf079c5aa36df84cd62b97c92530`
- Scope: `frontend/src/pages/LegalCenter.tsx`
- It distinguishes backend `404 "No published version."` from `404 "Policy not found."`
- It does not expose drafts.

Release path must remain:

`branch -> PR -> CI -> review -> merge -> deploy -> browser verification`

Do not edit production directly.

## 2. Canonical Public Legal Routes

| Policy / Center | Canonical route | Public behavior before publish |
|---|---|---|
| Legal & Privacy Center | `/legal` | Public empty state allowed |
| Terms of Service | `/legal/terms` | Published version only |
| Privacy Policy | `/legal/privacy` | Published version only |
| Cookie Policy | `/legal/cookies` | Published version only |
| Refund / Cancellation Policy | `/legal/refund` | Published version only |
| Payment Terms | `/legal/payment-terms` | Published version only |
| AI & Data Use Policy | `/legal/ai-data-use` | Published version only |
| Acceptable Use Policy | `/legal/acceptable-use` | Published version only |
| Data Retention Policy | `/legal/data-retention` | Published version only |
| Security & Data Protection Policy | `/legal/security` | Published version only |
| Third-Party Services Policy | `/legal/third-party` | Published version only |
| International Data Transfers Policy | `/legal/international-transfers` | Published version only |
| Business / Organization Terms | `/legal/business-terms` | Published version only |
| Government / Public-Sector Terms | `/legal/government-terms` | Published version only |
| Privacy Center / DSAR | `/privacy-center` | Auth/permission dependent |
| Cookie Preferences | UI action/modal | Public |

All Footer, Signup, Checkout, Pricing, Registration, Consent, Privacy Center, and Admin surfaces must use these canonical routes.

## 3. Canonical Policy Inventory

E-USAM should maintain 13 core policy types.

### 3.1 Terms of Service — `terms`

Must cover:
- eligibility and account creation
- account security
- acceptable account use
- course / simulation access
- digital-content license
- paid and free services
- subscriptions if applicable
- intellectual property
- user-generated content
- AI-assisted features
- service availability
- suspension / termination
- warranties / disclaimers
- limitation of liability
- dispute process
- policy updates
- contact details

Required unresolved fields:
- `[LEGAL ENTITY NAME REQUIRED]`
- `[REGISTERED ADDRESS REQUIRED]`
- `[GOVERNING LAW REQUIRED]`
- `[DISPUTE VENUE REQUIRED]`
- `[SUPPORT EMAIL REQUIRED]`

### 3.2 Privacy Policy — `privacy`

Must describe actual personal-data categories:
- identity/contact/account data
- authentication/security data
- education and learning activity
- progress, assessment and simulation data
- skills/career-path data
- transaction/billing metadata
- support communications
- consent records
- browser/device/log data
- cookie/analytics data
- institution affiliation where relevant
- AI inputs/outputs where applicable

Purposes:
- account operation
- learning delivery
- personalization
- assessments
- recommendations
- AI features
- support
- security/fraud prevention
- payment/refund handling
- analytics
- legal compliance
- service improvement

Rights/processes:
- access
- correction
- deletion
- restriction/objection where applicable
- portability where applicable
- consent withdrawal
- complaint/escalation

Required review placeholders:
- `[LEGAL BASIS REVIEW REQUIRED]`
- `[CHILDREN / AGE THRESHOLD REVIEW REQUIRED]`
- `[EGYPT PDPL / OTHER JURISDICTIONS REVIEW REQUIRED]`
- `[PRIVACY CONTACT REQUIRED]`

### 3.3 Cookie Policy — `cookies`

Must cover:
- necessary/session cookies
- preferences
- analytics/performance
- marketing only if actually used
- third-party cookies only if actually used
- duration
- consent categories
- preference changes
- browser controls
- consent withdrawal

Rules:
- optional cookies must not activate before required consent
- Reject Optional must work
- preferences must persist
- footer Cookie Settings must reopen the preferences UI

### 3.4 Refund & Cancellation Policy — `refund`

Must define:
- eligible purchases
- refund window
- digital-content exceptions
- consumption/access conditions
- subscription cancellation
- duplicate payments
- failed/reversed payments
- chargebacks
- bundles
- discounts/coupons
- provider processing timelines
- refund destination
- tax treatment
- fraud/abuse exceptions

Required owner decisions:
- `[REFUND WINDOW REQUIRED]`
- `[CANCELLATION WINDOW REQUIRED]`
- `[SUBSCRIPTION REFUND RULE REQUIRED]`
- `[BUNDLE REFUND RULE REQUIRED]`

Never promise behavior the backend cannot execute.

### 3.5 Payment Terms — `payment-terms`

Must cover:
- EGP as authoritative/base currency unless business policy changes
- display-only FX estimates
- taxes/VAT
- payment authorization
- provider role
- pending/failed/cancelled payments
- refunds
- disputes/chargebacks
- pricing errors
- receipts/invoices
- recurring billing if enabled
- fraud/security controls

FX rules:
- base amount remains EGP
- no compounding
- missing/stale rate → safe EGP fallback
- display estimates clearly labelled
- display currency never mutates the order base amount

Bank of Alexandria remains:

`REQUIRES PAYMENT PROVIDER CONFIRMATION`

until official docs/credentials confirm auth, transaction APIs, sandbox, 3DS, signatures, webhooks, refunds, idempotency, settlement and reconciliation.

### 3.6 AI & Data Use Policy — `ai-data-use`

Must explain:
- where AI is used
- what user data may be sent
- prompt/output retention
- model-improvement/training behavior
- human review where applicable
- recommendations/automation
- AI limitations
- educational/career guidance disclaimer
- prohibited sensitive input
- third-party AI processors if any
- deletion/retention
- opt-outs where supported

Never claim AI is always accurate or that data is never stored unless technically proven.

### 3.7 Acceptable Use Policy — `acceptable-use`

Prohibit:
- illegal activity
- abuse/harassment
- fraud/impersonation
- credential sharing
- unauthorized scraping
- unapproved security testing
- malware
- payment/access bypass
- assessment cheating
- IP infringement
- abusive automated usage
- misuse of AI features

Define enforcement, suspension, termination, and support/appeal process where appropriate.

### 3.8 Data Retention Policy — `data-retention`

Define retention for:
- account/profile data
- learning records
- certificates
- assessment history
- simulations
- AI interactions if retained
- transactions/invoices
- consent history
- security logs
- admin audit logs
- support tickets
- deletion tombstones where needed
- backups

Use `[RETENTION PERIOD OWNER/LEGAL REVIEW REQUIRED]` until approved.

### 3.9 Security & Data Protection Policy — `security`

Public version should cover:
- access control
- authentication
- MFA where supported
- encryption in transit
- encryption at rest where applicable
- backups
- audit logging
- incident response
- vulnerability management
- least privilege
- secrets management
- payment security
- admin access governance
- vendor security review

Required:
`[PAYMENT SECURITY / PCI SCOPE OWNER CONFIGURATION REQUIRED]`

Never claim certifications that have not been verified.

### 3.10 Third-Party Services Policy — `third-party`

Maintain actual processor/subprocessor categories:
- cloud/hosting
- email
- payment
- analytics
- monitoring
- AI
- support
- auth/identity
- CDN/content

For actual vendors record purpose, data category, location, transfer mechanism where relevant, DPA status and security-review status.

Do not list vendors not actually used.

### 3.11 International Data Transfers Policy — `international-transfers`

Cover:
- whether data can be processed outside the user's country
- destination categories
- safeguards
- contractual mechanisms where applicable
- processor controls
- user rights/contact

Jurisdiction-specific wording requires legal review.

### 3.12 Business / Organization Terms — `business-terms`

For schools, employers, universities, training providers, and enterprise customers.

Cover:
- organization account ownership
- admin authority
- seats/licenses
- provisioning
- billing
- controller/processor roles
- institution-provided learner data
- reports/analytics
- confidentiality
- security duties
- termination/export/deletion
- support/SLA if offered
- procurement terms

### 3.13 Government / Public-Sector Terms — `government-terms`

Potential topics:
- procurement compliance
- public-record duties
- residency/security requirements
- audit rights
- retention
- incident notification
- accessibility obligations
- sovereign/public-law requirements

Status until needed:
`[GOVERNMENT / PUBLIC-SECTOR LEGAL REVIEW REQUIRED]`

## 4. Consent Architecture

Store consent as evidence, not just UI state.

Capture:
- user ID when authenticated
- anonymous/session identifier where justified
- consent type
- accepted/rejected/withdrawn
- policy type/version
- locale
- timestamp
- source surface
- audit-event ID
- IP/device metadata only where legally approved and necessary

Never bundle unrelated optional consent into mandatory Terms acceptance.

## 5. Signup

Signup must link to Terms and Privacy.

If acceptance is required, persist the exact accepted policy version.

Do not record acceptance to unpublished/unavailable content as though the user accepted it.

## 6. Checkout

Paid checkout should expose:
- Terms
- Refund Policy
- Payment Terms
- Privacy Policy

Required:
- exact accepted policy version where acceptance is needed
- timestamp/consent audit
- no fake success
- unavailable provider → honest pending/unavailable state
- paid course cannot bypass checkout
- free-course path may remain separate

## 7. Cookie Consent & Preferences

Required UX:
1. first-visit banner where applicable
2. Accept Optional
3. Reject Optional
4. Cookie Settings
5. granular categories
6. persist choice
7. reopen from footer
8. withdraw/change later
9. EN/AR
10. RTL/LTR

Cookie Settings is a UI action/modal, not a dead link.

## 8. Privacy Center / DSAR

Support:
- access
- export
- correction
- deletion
- withdrawal
- objection/restriction where applicable
- status tracking
- identity verification for sensitive operations

Admin/processors need:
- queue
- assignment
- state
- timestamps
- notes/evidence
- audit log
- completion/rejection reason
- export/deletion processor hooks

Never mark a request fulfilled if the underlying work did not happen.

## 9. Policy Versioning

Each version should track:
- policy type
- slug
- language
- version
- title
- body
- status
- creator
- reviewer
- timestamps
- effective date
- retirement date
- superseded version
- change summary

Recommended lifecycle:
`DRAFT -> IN_REVIEW -> APPROVED -> PUBLISHED -> RETIRED`

Preserve the current simpler model if refactoring is not required.

Public APIs must return published versions only.

## 10. Publication Safety

Hard rules:
- drafts never public
- current-policy endpoints exclude drafts
- preview is authorized only
- publish/retire writes audit events
- historical versions are preserved
- consent references historical accepted versions
- EN and AR publication is intentional
- never auto-publish all drafts to make links work

## 11. Public Empty States

Known policy, unpublished:

EN: `This policy is being finalized and will be published here shortly.`
AR: `يجري حاليًا استكمال ومراجعة هذه السياسة، وسيتم نشرها هنا قريبًا.`

Unknown policy:

EN: `This policy could not be found.`
AR: `تعذر العثور على هذه السياسة.`

Index with no published policies:

EN: `Our policies are being finalized and will be published here shortly.`
AR: `يجري حاليًا استكمال ومراجعة سياساتنا، وسيتم نشرها هنا قريبًا.`

Always show `Back to Legal & Privacy Center`.

## 12. Footer

Footer Legal section:
- Legal & Privacy Center
- Privacy Policy
- Terms of Service
- Refund Policy
- Cookie Settings
- recommended: Payment Terms

Rules:
- canonical routes
- Cookie Settings opens preferences
- no `#` placeholders
- no dead buttons
- keyboard accessible
- EN/AR
- mobile friendly

## 13. EN / AR

Every policy:
- English
- Arabic
- correct LTR/RTL
- localized dates
- localized navigation
- no raw i18n keys
- Arabic legal text independently reviewed

## 14. Accessibility

Legal surfaces should have:
- semantic headings
- keyboard access
- visible focus
- readable contrast
- meaningful links
- responsive text
- modal focus handling
- screen-reader labels

## 15. Admin

Admin should support:
- policy list/filter
- create/edit draft
- review
- publish
- retire
- compare versions
- change summary
- audit trail
- current-published indicator
- effective date
- authorized draft preview

Policy publishing requires Legal/Admin permission, not generic finance access.

## 16. Audit Events

Log:
- draft create/edit
- review submission
- publish
- retire
- consent accept/reject/withdraw
- DSAR submit
- identity verification
- DSAR processing
- DSAR completion/rejection
- privacy export
- deletion execution

## 17. Secrets

Never put in legal docs/repo:
- private SSH keys
- PATs
- DB passwords
- AWS secrets
- bank secrets
- webhook secrets

## 18. Bank of Alexandria Readiness

Required before real activation:
- merchant agreement
- official API docs
- sandbox
- supported currencies
- fees
- settlement timing
- auth/capture model
- refund API/limits
- chargeback process
- 3DS
- webhook verification
- idempotency
- reconciliation
- privacy/DPA responsibilities
- PCI/security responsibilities

Until confirmed:
`REQUIRES PAYMENT PROVIDER CONFIRMATION`

## 19. FX Readiness

Base currency:
`EGP`

Rules:
- EGP authoritative
- Decimal/minor-unit safe
- display preference never rewrites base
- missing/stale rate → EGP fallback
- conversion labelled approximate/display-only
- do not guarantee bank/card settlement from an estimate

Until configured:
`REQUIRES FX PROVIDER CONFIGURATION`

## 20. Owner Decisions Still Required

- legal entity name
- registered address
- registration details where required
- tax/VAT treatment
- legal/privacy/support contacts
- governing law
- dispute venue/process
- minimum age
- parental-consent model if minors are allowed
- refund/cancellation windows
- subscription rules
- retention periods
- certificate retention
- enterprise rules
- marketing consent
- AI retention
- PCI/payment-security scope

Never invent these values.

## 21. Live Browser Verification

Legal:
- [ ] `/legal`
- [ ] `/legal/privacy`
- [ ] `/legal/terms`
- [ ] `/legal/refund`
- [ ] `/legal/cookies`
- [ ] `/legal/payment-terms`
- [ ] valid unpublished policy shows finalized message
- [ ] unknown slug shows not-found
- [ ] no draft body exposed
- [ ] Back link works
- [ ] Cookie Settings works

Language:
- [ ] EN
- [ ] AR
- [ ] LTR
- [ ] RTL
- [ ] no raw translation keys

Signup:
- [ ] links work
- [ ] versioned acceptance works where required

Checkout:
- [ ] legal links
- [ ] acceptance control
- [ ] no paid bypass
- [ ] no fake success
- [ ] honest pending/unavailable

FX:
- [ ] EGP authoritative
- [ ] selector
- [ ] safe no-rate fallback
- [ ] no compounding
- [ ] display-only label when conversion exists

Responsive:
- [ ] desktop
- [ ] 375–414px mobile
- [ ] AR mobile
- [ ] EN mobile

## 22. Hotfix Deployment Plan

After CI passes:
1. merge the hotfix PR into `main`
2. fetch production `origin/main`
3. prove `b69a3b0` is an ancestor
4. preserve rollback snapshot
5. build frontend from exact main
6. publish through existing production mechanism
7. no unrelated migrations/services
8. test `/legal`, privacy, terms, refund, bad slug, Cookie Settings
9. test EN/AR + desktop/mobile
10. confirm no draft leakage

## 23. Publication Plan

For each approved policy:
1. finish EN content
2. finish AR content independently
3. complete placeholders
4. legal/business approval
5. version/effective date
6. publish through Admin
7. verify API
8. verify public page
9. verify historical consent links
10. capture publication evidence

Do not bulk-publish drafts.

## 24. Definition of Done

Legal/privacy is production-complete only when:
- valid routes work
- known-unpublished vs unknown states are distinct
- no drafts leak
- all required policy types exist
- published policies are versioned
- EN/AR are reviewed
- consent references real versions
- Cookie Settings works
- DSAR works end-to-end
- audit logs work
- retention aligns with policy
- checkout legal acceptance is wired
- payment/FX wording matches reality
- permissions are correct
- live browser verification passes

## 25. Final Policy Matrix

| Policy | Slug | Required | Publish gate |
|---|---|---:|---|
| Terms of Service | `terms` | Yes | Legal review |
| Privacy Policy | `privacy` | Yes | Privacy/legal review |
| Cookie Policy | `cookies` | Yes | Privacy/legal review |
| Refund Policy | `refund` | Yes | Business + legal approval |
| Payment Terms | `payment-terms` | Yes | Payment/business/legal review |
| AI & Data Use | `ai-data-use` | Yes | AI/privacy/legal review |
| Acceptable Use | `acceptable-use` | Yes | Legal review |
| Data Retention | `data-retention` | Yes | Retention decisions + legal |
| Security | `security` | Yes | Security review |
| Third-Party Services | `third-party` | Yes | Processor validation |
| International Transfers | `international-transfers` | Yes | Jurisdiction/legal review |
| Business Terms | `business-terms` | Yes | Enterprise legal review |
| Government Terms | `government-terms` | As needed | Public-sector legal review |

## 26. Non-Negotiable Rules

1. Never expose draft legal content publicly.
2. Never auto-publish policies.
3. Never invent missing legal/business facts.
4. Never invent payment-provider behavior.
5. Never mutate EGP base amounts for display FX.
6. Never record consent to an unavailable document as accepted.
7. Never mark a DSAR complete unless processing actually completed.
8. Never hot-edit production instead of PR/CI/review.
9. Never delete policy/consent history needed for audit.
10. Never claim compliance/certification not verified.

## 27. Recommended Next Action

Approve/merge/deploy the safe unpublished-policy UX hotfix only after CI is green. Then rerun live browser verification.

Policy publication is a separate legal/owner action and must happen only after placeholders, business decisions, and EN/AR legal review are complete.
