# ADR-P07-007: PART B items (campaign tool, ad-hoc analytics, churn score, B2B seats)

Status: proposed. Nothing is built in slice 1; this records the recommendation so later slices do not reopen it.

## 1. listmonk (AGPL) or current Gmail/SES for campaigns
Recommendation: keep Gmail OAuth and SES (`core.GmailAccount`, SES backend) for win-back in slice 2. Add the send log, consent check, frequency cap, unsubscribe and 10% holdout in our own tables. If volume needs list tooling later, run listmonk as a separate service only, never vendored, never imported. Reason: two systems would split consent data; AGPL stays outside the repo.

## 2. Metabase (AGPL) for ad-hoc analysis
Recommendation: not in slice 1 or 2. First build the A4c metric dictionary and the read models, which dashboards need anyway. If analysts need free queries, run Metabase as a separate internal service on a read-only database replica (needs a replica and a read-only role first). Never expose it publicly.

## 3. Churn-risk score
Recommendation: rules first, with the reasons shown to the admin. Start from the A6 segments: bought once and inactive 60 or 90 days, stalled over 14 days, failed renewal. Score is a sum of named rules with weights stored in a table. No model until enough labelled outcomes exist. Needs `LearningEvent` from P03; it is not on main.

## 4. B2B seats
Recommendation: model later, not now. Sketch: `Organization`, `Seat` (organization, user, status, started, ended), `SeatLicense` (organization, package, count, period). Seat holders get entitlements through P13B; leaving a seat falls back to personal entitlements (edge case 26). Admin and billing for companies are a separate order flow (invoice, not card). Needs the owner to decide invoicing and contracts first.

## Consequences
No dependency added. No `DEPENDENCIES.md` entry needed now.
