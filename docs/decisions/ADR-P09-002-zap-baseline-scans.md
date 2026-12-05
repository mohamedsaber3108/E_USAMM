# ADR-P09-002: OWASP ZAP baseline scans

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
P09 PART B item 2. A scan sends many requests and can create data or trip rate limits. No staging host exists yet (SEC-13 is blocked on owner approval for a host).

## Options
1. Scan production. Risk of noise, lockouts and fake data on real users.
2. Scan staging only, passive baseline (no attack rules), on a schedule.
3. Skip scans.

## Decision
Option 2, after a staging host exists. Rules for the future setup:
- Target is the staging URL only. The runner refuses any other host.
- Passive baseline only at first. No active scan until the owner agrees.
- A dedicated test account with no real data. Payments stay off.
- Rate limits are raised for the scanner source address only, never globally.
- Output is stored as a file and summarised; findings of high severity open an Issue.

## Consequences
- Nothing is built in slice 1.
- Until staging exists, Semgrep and dependency audit are the only automated security checks, and they also wait for the CI problem (TST-04).
