# ADR-P04-008: Where simulation-verified certificates live

Status: proposed. Default taken, owner may change. Phase P04 (A5).

## Context
`courses.Certificate` has a non-null `course` FK and `unique_together (user, course)`. `CertificateService.generate_certificate(user, course, enrollment)` is built around a course. A simulation-verified certificate (S11) is for a skill, needs at least 3 distinct scenarios, and a learner may hold several. Issuance also needs the `cert.sim_verified` entitlement or a paid `cert_fee` order (07 section 3), and P13B is not on main.

## Options
1. New model `SimulationCertificate` (user, rule FK, competencies tested, difficulty, scenarios passed, scores, dates, verification code, revoked fields).
2. Make `Certificate.course` nullable, add `kind` and a skill field, relax the unique rule.

## Decision
Option 1. Reason: additive, no change to the course certificate flow, signals, admin or the existing verification page. Option 2 edits a live table and its unique constraint and touches every caller.

Verification: the code format and public verify route reuse the pattern of `Certificate.verification_code`. A unified verify page that looks in both tables is a later task for P05 or P07.

Issuance gate: `evaluate(rule, user)` passes only with at least 3 distinct scenarios at or above the rule's difficulty, each above threshold, and no critical flag. Then `entitlements.has(user, "cert.sim_verified")` or a paid `cert_fee` order. Until P13B lands the check is a deny-by-default stub, so nothing is issued by accident.

## Consequences
- Two certificate tables. The learner "My certificates" page must read both later.
- If the owner picks option 2, T8 is replaced by a nullable-FK migration and a service change; the evaluator stays the same.
