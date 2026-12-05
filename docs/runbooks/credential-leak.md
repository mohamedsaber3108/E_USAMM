# Runbook: credential leak

A credential is a key, password, webhook secret, or signing secret. This repo has a past incident: AWS keys were found in docs and in git history (`AGENTS.md`, finding F-01 in `docs/audit/P00_CODE_ONLY_REPORT.md`). Treat every leak as real until proven otherwise.

## 0. Take a backup first

Before you change any credential, take a database dump ([BACKUP_RESTORE_DRILL](../ops/BACKUP_RESTORE_DRILL.md)) and record its path. Copy the current env file to a safe place under a dated name, and never paste its content into chat, a PR or a log. If a new key breaks the app, the old env file copy is the rollback. If the old key is the leaked one, do not put it back. Fix forward with a new key.

Rollback for this runbook: restoring an old value is only for a non-leaked key that was changed by mistake.

## 1. Contain (first 15 minutes)

1. Say what leaked, where, and since when. Use env names only, never values. Example: "`AWS_SECRET_ACCESS_KEY` was in a pasted log".
2. Make the exposed place private or remove the text from it (chat message, gist, public repo, PR). Removing text does not make the secret safe. Rotate it anyway.
3. Rotate at the source (step 2). The owner or the account holder does this. Owner to fill: who holds each account.

## 2. What to rotate, by env name

The names below come from `backend/.env.example` and settings files. Values are on the server only.

| Env name | Where it is used |
|---|---|
| `SECRET_KEY` | Django signing. Changing it logs everyone out. |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Bedrock (AI), SES. Rotate in the AWS console, then check AWS CloudTrail for use by others. |
| `AWS_COGNITO_APP_CLIENT_SECRET` | Cognito sign-in |
| `BANK_OF_ALEXANDRIA_API_KEY`, `BANK_OF_ALEXANDRIA_WEBHOOK_SECRET` | Payment provider. Also `STRIPE_*`, `PAYMOB_*`, `FAWRY_*`, `MPGS_*` if set. |
| `CAREER_API_KEY` | Course API for the Career product. Empty or under 32 characters turns the API off. |
| Database user password | Env file for `eusam-db` and the backend. Owner to fill: env name and the rotation steps. |
| `.env.production` | Compose env file. Holds most of the above. |

For payment secrets also read [payment-outage.md](payment-outage.md), section 3. Stop new payments first when a payment key leaked.

## 3. Rotate

1. Create the new key at its source. Keep the old key alive for a few minutes only if the app would break without it. For a leaked key, disable it as soon as the new one works.
2. Put the new value in the env file on the server. Set the file so only the service user can read it. Owner to fill: the live env file path and its owner.
3. Restart `eusam-backend`. Restart `eusam-worker` too, because it reads the same env file.
4. Run `scripts/verify_production.sh`.
5. Disable or delete the old key at its source. This cannot be undone, so do it only after the new key works.

## 4. Look for misuse

- AWS: CloudTrail and the Bedrock usage for unknown calls. The app's own count is in `AIUsageDay`, so a big gap between the AWS bill and app counts is a sign.
- Payments: the provider dashboard for refunds or new payouts.
- App: `core.AdminAuditLog` and recent admin sign-ins. Owner to fill: the sign-in log source on the server.
- If the database password leaked, treat data as read. Owner decides on user notice. First-time legal text needs the owner.

## 5. Clean the repo

1. Search the tree for the leaked value as a whole string, without printing it. Report only file names.
2. A secret in git history needs a history rewrite and a force upload, which the owner must approve. Rotation is the real fix, so do it first. Owner to fill: the approval.
3. Keep `.env.example` blank of real values. A secret found in `.env.example` is a regression of the past incident. Open a PR.

## 6. Close

Write down: what leaked, rotated names, times, who approved, dump path. Never write the values.
