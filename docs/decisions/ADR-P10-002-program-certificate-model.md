# ADR-P10-002: Where program (diploma) certificates live

Status: proposed. Default taken, owner may change. Phase P10 (A2).

## Context
`courses.Certificate.course` is a non-null FK and `unique_together (user, course)`. `CertificateService.generate_certificate(user, course, enrollment)` is course-only and draws all text in Helvetica with no Arabic shaping (no `registerFont` in `backend/services/certificate_service.py`). A diploma covers several courses and a capstone. ADR-P04-008 chose a separate `SimulationCertificate` for the same reason. The sim-verified rule (P04 T8) and the entitlement check (P13B T6) are not merged.

## Options
1. New model `ProgramCertificate` (user, program, enrollment, issued at, verification code, revoke fields, metadata JSON).
2. Make `Certificate.course` nullable and add a program FK; relax the unique rule.

## Decision
Option 1. Reason: additive; the live course certificate flow, admin, signal handlers and verify page are untouched. Option 2 edits a live table and every caller found by grep (`courses/views.py`, `core/engines/certificates.py`, `users/views.py`, management commands).

Slice 1 stores the record and the rule only. No PDF, no email.
- Issue rule: every required `ProgramItem` is complete (ADR-P10-003). One certificate per user and program (unique).
- `requires_sim_verified` is a flag inside `completion_rules`. When true, slice 1 denies issue (stub). It is replaced after P04 T8 and P13B T6 are merged.
- Verification code uses the same SHA256 pattern as `Certificate.verification_code`. A public verify route and a combined "my certificates" list are slice 2.
- Refund and revoke: fields exist; the refund link is a P13B and legal item (pack edge case 34).

## Consequences
- Three certificate tables exist after P04 and P10 (course, simulation, program). The learner page must read all of them later.
- The PDF needs an Arabic font and shaping library. That is a new dependency and needs a DEPENDENCIES.md entry and an owner decision before slice 2.
- If the owner picks option 2, T4 becomes a nullable-FK migration plus a service change. The rule code stays.
