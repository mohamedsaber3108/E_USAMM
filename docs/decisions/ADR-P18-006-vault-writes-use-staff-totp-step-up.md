# ADR-P18-006: Vault writes need a recent staff TOTP check, always

Status: proposed. Default taken, owner may change. Replaces the verifier part of ADR-P18-003.

## Context
ADR-P18-003 planned a step-up gate that blocks writes until a real second factor exists. PR 140 now provides one: staff TOTP, recovery codes and `require_recent_mfa()` in `backend/api/users/staff_mfa.py`. The vault write views (PR 148) do not use it. `step_up_ok()` in `views_ai_control.py` returns True when `ADMIN_MFA_REQUIRED` is off and False when it is on. So today a stolen super-admin session can store keys with no second factor, and turning the MFA flag on refuses every write.

## Decision
- Every write under `/api/v1/admin/ai-control/` (create, rotate, deactivate, primary, test, discover, routes, kill switch, budgets) calls `require_recent_mfa(request, minutes=5, force=True)`.
- `force=True` means the check runs even while `ADMIN_MFA_REQUIRED` is off. Enrolment endpoints return 404 while that flag is off (PR 140). So the flag goes on first (activation step S3), then the first credential is added (S4).
- Failure answers HTTP 403 with code `mfa_step_up_required`. The reason field must hold at least 10 characters and goes to the audit row.
- Reads (list, routes, usage) need no step-up.
- The check is per user, not per session (PR 140 shortcut). Accepted for now.

## Alternatives
- Keep `step_up_ok` as it is: leaves writes open while the flag is off. Rejected.
- Block writes with 503 until the flag is on (ADR-P18-003 wording): same effect as `force=True` but gives a worse message. Rejected.
- Cognito re-auth: not a recent-check the server can read. Rejected.

## Consequences
- Keys are optional, so AI keeps running on env keys or the default chain while the owner enrols TOTP.
- Tests must enrol a staff user or patch the helper.
- If TOTP is lost: break-glass `reset_staff_mfa`, audited.

## Risks and undo
Wrong wiring could lock all super admins out of the vault page. Undo: revert the one PR. Env keys keep working.
