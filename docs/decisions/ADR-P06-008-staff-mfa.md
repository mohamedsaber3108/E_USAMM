# ADR-P06-008: Staff MFA (TOTP) status, risks and gate before enabling

Status: accepted. Extends ADR-P06-002. Applies to PR 140.

## What exists

- TOTP (django-otp, a hard dependency in INSTALLED_APPS) and 10 one-time recovery codes.
- Endpoints under `/api/v1/auth/staff-mfa/`: enrol, confirm, verify, recovery-codes/regenerate.
- Per-user lock: 5 failed codes (TOTP, confirm or recovery) in 15 minutes lock the user for 15 minutes. State is in `StaffMFAState` (database, migration 0011).
- Audit rows (`core.audit.record`): mfa_enrol, mfa_confirm, mfa_verify_success, mfa_verify_failure, mfa_lock, mfa_recovery_use, mfa_recovery_issue, mfa_recovery_regenerate, mfa_reset.
- Break-glass: `manage.py reset_staff_mfa --email <address> --operator <name>`. Audited.
- Regenerating codes always needs a step-up (verified within 5 minutes).
- `ADMIN_MFA_REQUIRED` stays False by default. While it is off, all four endpoints (enrol, confirm, verify, regenerate) return 404 and create no device, key or state.
- The lock is checked inside the same database transaction as the code check, under a row lock (`select_for_update` on the user's `StaffMFAState`). A failure is counted and the lock re-checked together, so a 6th attempt right after the 5th is refused. SQLite ignores row locks, so parallel locking is not proven by the tests (they run attempts one after another). Prove it on PostgreSQL before turning the flag on.
- `reset_staff_mfa` writes both `--operator` and the OS user (`getpass.getuser()`, fallback `unknown`) to the audit row.

## Known risks (open)

1. **TOTP key stored unencrypted.** `TOTPDevice.key` is hex text in the database. `secret_box` is not on main yet (PR 104). Plan: once PR 104 merges, encrypt the key with `secret_box` in a follow-up PR with a data migration for existing devices. Until then, a database read leaks every staff TOTP key. No device exists in production while the flag is off.
2. **First enrolment needs only the password.** A stolen password lets the attacker enrol their own device.
3. **Flag protects nothing yet.** Nothing but the MFA endpoints and regenerate use step-up.
4. Recovery-code hashes use `SECRET_KEY` as the HMAC key. Rotating `SECRET_KEY` voids all codes. Note this in the deploy sheet or add a separate pepper.
5. Step-up time is per user, not per session.

## Decision: gate before the flag may be turned on

`ADMIN_MFA_REQUIRED` must NOT be set to true in any environment until a separate PR has:

1. Wired the MFA gate on the Django admin site (`has_permission`) and on every `IsAdminUser` view (one shared permission class), with a coverage test that fails when a staff view lacks the gate.
2. Hardened first-time enrolment: a signed one-time email link, or approval by a super admin. Enrol and confirm must be blocked when the user already holds recovery codes and the flag is on.
3. Encrypted the TOTP key with `secret_box` (risk 1), once PR 104 is on main.

Rollback: set `ADMIN_MFA_REQUIRED=false`. If a staff user is locked out, run `reset_staff_mfa`.
