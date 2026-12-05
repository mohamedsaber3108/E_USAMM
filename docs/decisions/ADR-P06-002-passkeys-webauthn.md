# ADR-P06-002: Passkeys (WebAuthn) as a second factor

Status: proposed. Decision for slice 1: defer. TOTP first.

## Context
Pack A4 makes TOTP mandatory for staff; PART B asks to evaluate passkeys. `django-otp` is not yet a
dependency (`backend/pyproject.toml`).

## Options
1. TOTP only (django-otp). Smallest, widely used.
2. TOTP plus WebAuthn through a django-otp plugin or the `webauthn` library. Phishing resistant.
3. WebAuthn only. Too early; breaks staff without a device.

## Decision
Ship TOTP with recovery codes first (option 1). Record WebAuthn as a follow-up (option 2).
Candidate packages, licence and maintenance status are NOT verified here. Before adding any, check
the licence and last release and record a row in `docs/decisions/DEPENDENCIES.md` (global rule 8).

## Consequences
Staff factor model must allow more than one device type, so do not hard-code TOTP in the
`@requires_step_up` design.
