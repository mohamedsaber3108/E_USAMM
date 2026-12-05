# ADR-P05-006: Simulation-verified certificate layout and verification page

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context

The pack (A5) says: extend `CertificateTemplate` with `kind=simulation_verified`, layout with skill title, competencies, difficulty, scenarios passed, score, dates and a verification QR or link to a privacy-safe evidence view. Code: `CertificateTemplate` has design fields, text fields and `show_qr_code`; a grep for "kind" in `courses/models.py` finds nothing. `Certificate.course` is non-null and unique with user. The P04 plan (ADR-P04-008) chose a new `SimulationCertificate` model, and P04 owns issuance (at least 3 distinct scenarios, decision S11). A public page `CertificateVerify.tsx` exists for course certificates; its code was not read.

## Decision

1. P05 does **not** issue certificates and does not change the issuance rules. It only renders what P04 issues.
2. Add a nullable `layout_kind` to `CertificateTemplate` (values: empty means course, `simulation_verified`). Existing templates are unchanged. This is smaller than a second template model.
3. The verification page for a simulation certificate shows: skill title, competencies tested, difficulty, scenarios passed (titles), score, dates. It never shows email, full name beyond what the learner agreed to show, raw logs or decision text. The evidence report is a summary with tick-level evidence labels only if the learner opted in.
4. Unknown or revoked code returns a plain not-found view, not an error with details.
5. Certificate wording, fee and validity are owner and legal inputs. No legal text is written here.

## Consequences

- Course certificates and their tests stay untouched.
- If P04 ADR-P04-008 is changed by the owner (extend `Certificate` instead), T17 changes only its data source.
- Migration: yes (nullable field; number from the Lead).
