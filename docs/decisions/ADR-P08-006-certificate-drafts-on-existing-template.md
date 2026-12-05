# ADR-P08-006: AI certificate designs are draft rows on CertificateTemplate

Status: proposed (default taken, owner may change).

## Context

`courses.CertificateTemplate` already holds colours, fonts, images, text, `is_active`, `is_default`. `CertificateService` renders with `CertificateTemplate.get_default()`, which returns the default or the first active row. `Certificate.template` is a SET_NULL foreign key. The template has no status, no version and no Arabic text fields. Certificates have `verification_code` and revocation, and these must keep working.

## Decision

- Add `status` (draft, approved, retired), `version`, `title_ar`, `message_ar` to the existing model, with defaults. Existing rows become `approved`. No new template model.
- `get_default()` returns approved rows only.
- Rows made by the agent are `status=draft`, `is_active=False`, `is_default=False`. Approval is a human admin action with an audit row.
- Edits to an approved template create a new version row, so issued certificates keep their layout.
- The agent proposes layout and colours from USAM tokens and the existing logo file. It does not write wording that carries legal meaning; wording is placeholder until the owner supplies it.
- No template is deleted. Old ones are set to `retired`.
- Verification code, public verify page and revocation are not touched.

## Alternatives

- New `AICertificateDesign` model: a second source of truth for the renderer. Rejected.
- Let drafts be active: a draft could be printed on a real certificate. Rejected.

## Risks and undo

One additive migration. If `get_default()` has no approved row, issuance fails as it does today with no template; the backfill prevents this. Undo: ignore the new columns.
