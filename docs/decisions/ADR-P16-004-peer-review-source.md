# ADR-P16-004: Where the "peer reviewed" fact comes from

Status: proposed (default taken, owner may change).

## Context
- Gate 9 of the Bar needs a human review fact. The QA service reads `getattr(course, "is_peer_reviewed", False)` (`quality_assurance_service.py:771`).
- No `is_peer_reviewed` field exists on `Course` or anywhere else in `backend/` (grep). So any domain with `require_peer_review=True` (seeded for ai-ml, data, cybersecurity) always fails the gate.
- `GenerationAudit` already has `status` (`pending`, `approved`, `rejected`, `auto_approved`), `reviewed_by`, `reviewed_at`, `review_notes`.
- `knowledge_service.log_generation` sets `auto_approved` when a score is 70 or more. That is a machine result, not a human review.

## Options
| Option | For | Against |
|---|---|---|
| A. Add a `Course.is_peer_reviewed` boolean | Simple read | Migration on the busiest model; second place for the same fact; no reviewer or date |
| B. Use the latest `GenerationAudit` with status `approved` and `reviewed_by` set | No migration; has who and when; reuses existing admin | Needs a rule that `auto_approved` does not count |
| C. New review model | Most flexible | New table for one fact |

## Decision
B. A course is reviewed when its latest `GenerationAudit` has status `approved` and a non-empty `reviewed_by`. `auto_approved` never counts. Gate 9 also reads a `is_peer_reviewed` attribute if one is ever added. The random 10 percent sample from the pack is a later task and uses the same fields.

## Consequences
- Peer-review domains can pass the gate for the first time, after a human approves in admin.
- Content generated without an audit row (old seed courses) has no review fact and fails where review is required. This is correct but may surface in the baseline report.
- Undo: revert the one read; no data change.
- The approval stores a content hash with an HMAC signature (key: `SECRET_KEY`) in `GenerationAudit.metadata`. A missing or bad signature counts as stale. The hash covers cards and lessons only. It does not cover modules, course fields or quiz data.
- Risk: a reviewer approves by habit. `reviewed_by` and `reviewed_at` make it traceable.
