# ADR-P06-006: Feature flag evaluator

Status: accepted (P06 task 5)

## Decision

`api/admin_ai/flags.py` decides if a flag is on for one caller.

- Unknown key: off.
- Known key with no row: the default in `MODULES`.
- With a row: kill switch (off), then `enabled`, then expiry, then environment, then `rollout_pct`.
- `rollout_pct` uses a stable hash of key and user id. No user means only 100 percent is on.

## Browser exposure

`GET /api/v1/flags/` needs a signed-in user. It returns only keys whose row has
`client_visible=True` (default False). A key with no row is not sent. The browser
treats a missing key as off.

## Environment fallback order

The flag's `environment` field is compared with the current environment. The current
environment is found in this order:

1. `settings.ENVIRONMENT`
2. the env var `ENVIRONMENT`
3. empty string

A blank `environment` on the flag means all environments. If the flag has an
environment set and the current one is empty, the flag is off (fails closed).

## Throttling

The view sets no `throttle_classes`, so the project defaults apply. In production
these are `ClientIPAnonRateThrottle` and `ClientIPUserRateThrottle`
(`config/settings/production.py`, `DEFAULT_THROTTLE_CLASSES`).
