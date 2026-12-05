# ADR-P18-003: Step-up before django-otp exists

Status: proposed. Default taken, owner may change.

## Context
The pack asks for "step-up MFA within the last 5 minutes" on sensitive AI Control actions. In the code the only MFA is Cognito login MFA (`cognito/mfa/verify/` in `backend/api/users/urls.py`). There is no `django-otp`. ADR-P06-002 chose passkeys (WebAuthn) for admin. That is not built yet.

## Decision
Build a small step-up gate that does not depend on how the second factor is checked:
- `services/step_up.py` issues a short grant (5 minutes) bound to the user id and a scope such as `ai_control`. It is stored server side (cache with DB fallback), not in the token.
- Sensitive views call `require_step_up(request, scope)`. No valid grant gives HTTP 403 with code `step_up_required`.
- Each sensitive request also needs a non-empty `reason` (at least 10 characters). It goes to `AdminAuditLog.reason`.
- A grant is issued only by a verifier function. Today the verifier is the existing Cognito MFA re-check for the signed-in user. When the P06 passkey or TOTP verifier lands, only that one function changes.
- Until a real second factor can be proven, the AI Control write endpoints stay off: they return 503 `step_up_unavailable`. Read-only pages and the IAM role path need no vault, so go-live is not blocked.
- Lock the scope for 15 minutes after 5 failed attempts. Audit failures.

## Consequences
- No new dependency now. No fake MFA: writes are blocked rather than weakened.
- Owner must confirm which verifier to use (passkey, TOTP, or Cognito re-auth).
