# ADR-P18-007: Encrypt the staff TOTP key with secret_box

Status: proposed. Default taken, owner may change. Closes risk 1 of ADR-P06-008.

## Context
PR 140 stores the TOTP key in `django_otp` `TOTPDevice.key`. In the installed library that is a hex `CharField(max_length=80)` with a hex validator. A database read leaks every staff key. `secret_box` (PR 104) can encrypt, but a Fernet token is longer than 80 characters and not hex, so it cannot be written into that column.

## Decision
- New nullable text column `StaffMFAState.encrypted_totp_key` (one staff TOTP device per user, name `staff-totp`).
- Enrolment: generate the real key in memory, store `secret_box.encrypt(key_hex)` in `encrypted_totp_key`, and store a random placeholder of valid hex in `TOTPDevice.key`. The otpauth URI is built from the real key and shown once.
- Verify and confirm: decrypt into memory, set `device.key` on the in-memory object, call `verify_token`, never `save()` that object with the real key.
- If `AI_CREDENTIALS_MASTER_KEY` is missing or the token cannot be decrypted: refuse with 503 and an audit row. No fallback to the plain column.
- Backfill: `manage.py encrypt_staff_totp_keys`, dry run by default, idempotent, never prints keys. No data migration. While `ADMIN_MFA_REQUIRED` is off no real device exists, so the run is expected to find none.
- The same master key and the same re-encrypt command pattern as the vault (`reencrypt_ai_vault` also covers this column).

## Alternatives
| Option | Why not |
|---|---|
| Subclass the device model and widen the column | Needs a custom device model and a migration of the library table, and upgrades of django-otp get harder. |
| Derive the TOTP key from a server secret | Cannot rotate per user, and one leak exposes all. |
| Leave plain until passkeys (ADR-P06-002) | Risk stays for an unknown time. |

## Consequences
- Losing the master key locks staff out of TOTP. Recovery codes (hashed, separate) and `reset_staff_mfa` stay as break-glass.
- Master key and TOTP now share one blast radius. Document it in the deploy sheet.

## Risks and undo
Bad handling can lock all staff out. Prove on staging first (activation step S3). Undo: revert the code; run the backfill in reverse is not provided, so keep a database backup before the first run. Placeholder keys cannot be used to log in.
