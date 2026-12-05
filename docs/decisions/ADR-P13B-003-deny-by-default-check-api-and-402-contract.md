# ADR-P13B-003: Deny-by-default check API and the 402 contract

Status: proposed (slice 1). Default taken, owner may change.

## Context
Pack API: `has`, `value`, `remaining`, `consume`, `refund_usage`, `grant_package`, `revoke_package`, `can_access_course`, plus DRF `@requires_feature`, `@consumes`, `HasEntitlement`. Error contract: HTTP 402 with `code`, `feature`, `limit`, `used`, `resets_at`, `upsell`.

Code facts:
- The only 402 today is `enroll` in `backend/api/courses/views.py` (about line 217): `{"detail": "This course requires purchase."}`. No `code` field.
- Card unlock returns **403** with `code: card_locked` (`courses/views.py`, `guided.is_locked`). Course content without enrollment returns **403** with a plain `detail`. Pack 07 says the unlock policy returns 423.
- The AI workspace views (`backend/api/ai_workspace/views.py`) are `IsAuthenticated` only. `chat` does not look up an enrollment at all. Practice list and detail are `AllowAny`.
- Per-user AI cap exists in `services/ai_budget.py` and is applied through `ai_budget.for_user` only in `ai_coach/views.py` (two places) and `admin_ai/views.py`. Workspace calls count only against the all-users cap.

## Decision
1. Deny by default. A key with no `FeatureDefinition` row, an inactive feature, an unknown user, an anonymous user or any internal error returns "not entitled" (`has` False, `remaining` 0, `consume` raises). Redis down means read the database. The check never fails open.
2. Slice 1 builds the service functions `has`, `value`, `remaining`, `consume`, `refund_usage`, `grant_package`, `revoke_package`, `can_access_course`, and the 402 exception class `EntitlementDenied` with the pack payload. It adds the decorator and permission class but wires them into no existing view.
3. The 402 body is exactly the pack shape: `code` (`feature_locked` or `entitlement_exceeded`), `feature`, `limit`, `used`, `resets_at` (ISO, UTC), `upsell` (list, empty in slice 1 because packages have no price rows). The existing `enroll` 402 keeps its body; a later task adds `code: course_purchase_required` without removing `detail`.
4. Status codes already used by the learner app (403 `card_locked`, 403 not enrolled) are NOT changed in slice 1. Changing them to 423 would break the current frontend and tests. The pack's 423 is recorded as "default not taken, owner may change"; P01 owns that decision.
5. `can_access_course(user, course)` returns `AccessDecision(reason, upsell)` with reasons `free`, `purchased` (existing enrollment), `package`, `org`, `preview`, `locked`. It runs before `guided.is_locked` in a request, as pack 07 section 2 says. Staff keep today's bypass (`request.user.is_staff` in `content`).

## Consequences
New code paths return 402 only where a later slice wires them. Every wire-up is one call to one function, so the grep gate from the pack ("no direct plan checks remain") is a single pattern search.

## Rollback
Not wired in slice 1, so nothing to roll back at runtime. Remove the module and tests.
