# ADR-P16-001: Build the Quality Bar on the existing publish gate

Status: proposed (default taken, owner may change).

## Context
- Pack P16 A5 defines 10 gates; file 07 says no generator publishes content that fails the Bar, and an override needs a reason and an audit log.
- `QualityAssuranceService.validate_for_publishing` (`backend/services/quality_assurance_service.py:704`) already runs completeness, balance, translations, evidence, source tier, peer review, Arabic gate and parity, and returns `valid`, `blocking_issues`, `warnings`.
- Only `views_ai_generator.py` blocks on it. Bulk publish in `courses/admin.py` and `generate_course_ai.py` run it and publish anyway. `ContentPipeline.validate` swallows errors.
- Gates 2, 3, 6, 8 and 10 cannot be measured yet (no chunks, no judge, no item data).

## Options
| Option | For | Against |
|---|---|---|
| A. New standalone Bar service beside the QA service | Clean slate | Two gates that disagree; repo already has this problem |
| B. Wrap existing checks as numbered gates in a thin registry, called by `validate_for_publishing` | One source of truth; reuses tested code | Registry is a new small module |
| C. Turn on blocking everywhere now | Strict | Unknown number of live courses fail; no baseline |

## Decision
B. Gate statuses are `pass`, `warn`, `fail`, `not_run`. A gate that cannot be measured is `not_run` with a reason and never counts as pass. Mode setting `QUALITY_BAR_MODE`: `warn` (default, nothing blocks that did not block before) or `enforce`. One helper decides publish for all routes. An override needs a reason and writes `core.AdminAuditLog`. A baseline report (read-only) comes before any switch to `enforce`.

## Consequences
- No behaviour change on day one. The owner sees real numbers first.
- Gates fill in as P15, P14, P17 and P09 land, without changing the contract.
- Undo: set mode to `warn`; the registry is additive.
- Risk: warn mode keeps the three leaky routes open until the owner switches mode.
