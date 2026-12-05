# Runbook: payment outage

## 0. Take a backup first

Before any change: take a database dump and record it (see [BACKUP_RESTORE_DRILL](../ops/BACKUP_RESTORE_DRILL.md) and section F of `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`). Write down the file path and size. Payment tables hold money records, so never edit them without this dump.

Rollback for this runbook: put the env value back to what it was (write the old value down before you change it) and restart the backend. See step 4.

## 1. Know the state of payments

- Payments are meant to stay off until the owner turns them on. The closeout files name a switch `PAYMENTS_ENABLED` (`docs/closeout/CHECKLIST.md`, `docs/closeout/REMAINING.md`).
- Code check on this commit: the name `PAYMENTS_ENABLED` is **not read by any backend Python file**. The only payment setting in code is `PAYMENTS_DEFAULT_PROVIDER` (default `manual`, `backend/config/settings/base.py`, `backend/.env.example`). Owner to fill: where and how `PAYMENTS_ENABLED` is applied (another branch, nginx, or the frontend).
- With `PAYMENTS_DEFAULT_PROVIDER=manual`, no provider key is needed. Staff confirm an order by hand at `POST /api/v1/payments/orders/<id>/confirm/` (`backend/api/payments/views.py`).
- A provider stays disabled until its merchant id is set (`backend/.env.example`).

## 2. Find what is failing

1. Run `scripts/verify_production.sh`. It does not test checkout, so also read the logs.
2. Read the backend logs. Systemd model: `journalctl -u eusam-backend`. Compose model: the logs of `eusam-backend`.
3. Check the webhook route `/api/v1/payments/webhook/<provider>/`. It is signed, throttled (`PaymentWebhookIPThrottle`), and exempt from the origin check (`backend/middleware/origin_check.py`).
4. A webhook that fails the signature check is expected to refuse. Do not turn the check off.

## 3. Stop new payments (kill switch)

Pick the first option that exists. Do not guess.

1. If `PAYMENTS_ENABLED` is wired on the server: set it to a false value in the env file (`.env.production` for compose). Owner to fill: the exact false value and where it is read.
2. Set `PAYMENTS_DEFAULT_PROVIDER=manual`, so no card provider is used. Keep the provider keys unchanged.
3. Remove or blank the provider's merchant id env name (for example `BANK_OF_ALEXANDRIA_MERCHANT_ID`). The provider then stays disabled. Write the old value down first, in a safe place, not in chat.

Then restart only the backend (`eusam-backend`). The worker (`eusam-worker`) needs a restart only if you changed values it reads.

## 4. Orders already paid but not settled

- Do not edit the database by hand.
- List the orders from the staff admin. Confirm each order through the staff confirm route after you check the provider's own dashboard.
- Owner to fill: the provider dashboard login and who holds it.

## 5. Check and close

1. Run `scripts/verify_production.sh`. Every line must pass.
2. Put a test order through only if the owner says so. Payments to live need the owner.
3. Write down: time, what failed, what you changed, the dump path.

## 6. Do not

- Do not print provider keys or webhook secrets.
- Do not enable a live provider without the owner (spend and legal rules).
- Do not restore the database for a payment outage unless the owner types the confirmation in chat. See [database-issue.md](database-issue.md).
