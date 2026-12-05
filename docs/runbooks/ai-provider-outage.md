# Runbook: AI provider outage

## 0. Take a backup first

Before any env change, take a database dump (see [BACKUP_RESTORE_DRILL](../ops/BACKUP_RESTORE_DRILL.md)) and copy the current env file to a safe place under a dated name. Do not paste its content anywhere. AI features write usage counts to the database (`AIUsageDay`), so a dump keeps them.

Rollback for this runbook: put the old env values back and restart `eusam-backend`. Every step is an env change or a restart.

## 1. How AI calls work (from code)

- The default provider is `AI_PROVIDER` (default `bedrock`) in `backend/services/ai_service.py`. Region: `AWS_BEDROCK_REGION` (default `us-east-2`).
- Each task type has a fallback chain, tried in order. `FALLBACK_CHAINS` in `backend/services/ai_service.py`. Example: course generation tries Nova Pro, then Llama 3 70B, then Nova Lite. The coach and tutor try Nova Lite, then Nova Micro.
- The chains name model ids in code. They are not pruned when a model is missing. `validate_models` (management command in `backend/api/translation/management/commands/validate_models.py`) compares them to the account's models. Run it read-only to see the gaps.
- A daily call cap blocks calls when it is reached (`backend/services/ai_budget.py`). `AI_DAILY_CALL_MAX` (default 1500) for all users. `AI_USER_DAILY_CALL_MAX` (default 50) per user. A value of 0 blocks all calls. A bad value or an unreadable count also blocks all calls (fail closed).
- A health probe runs on a schedule. `AI_PROBE_DAILY_MAX` (default 288 per day, 0 turns it off). It reports "skipped" when `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` are not set (`backend/services/ai_probe.py`).
- The admin AI chat has its own switch: `ADMIN_AI_OPERATOR_ENABLED` (`backend/api/admin_ai/operator_policy.py`). When it is off, the chat returns 503 and makes no model call.
- Prompts mask e-mails and phones when `AI_MASK_PII` is on (default 1).

## 2. Find the cause

1. Open `/api/v1/admin/health/` as staff. Read the AI probe and usage fields.
2. Read the `eusam-backend` and `eusam-worker` logs. Look for access denied, throttling, model not found, or "cannot read the daily count".
3. Is the cap the cause? Compare today's usage with `AI_DAILY_CALL_MAX`. Usage resets at the UTC day change.
4. Is a model missing? Run `validate_models` and read the gaps.
5. Is it the provider? Owner to fill: the provider status page link and the AWS account support route.

## 3. Act

| Cause | Action |
|---|---|
| Daily cap reached, and the owner approves more spend | Raise `AI_DAILY_CALL_MAX` in the env file, restart `eusam-backend`. Owner to fill: the approved ceiling. |
| One user hit their cap | Nothing to fix. The cap works as designed. |
| Provider down, fallback also fails | Leave the AI features failing. Do not add a new provider in an incident. Tell the owner. |
| A model in a chain was retired | Edit `FALLBACK_CHAINS` in a PR and deploy it with [bad-deploy.md](bad-deploy.md) safeguards. Model lists should come from the account, not be hardcoded (`AGENTS.md`). |
| Credentials expired or wrong | Owner to fill: where the AI credentials live on the server (env file name `.env.production` for compose, or the backend's own `.env`). See [credential-leak.md](credential-leak.md) if they were exposed. |
| Admin AI chat misbehaving | Set `ADMIN_AI_OPERATOR_ENABLED` to a false value. Restart `eusam-backend`. |
| Cost runaway | Set `AI_DAILY_CALL_MAX=0` to block all calls. Restart `eusam-backend`. Undo by restoring the old value. |

Restart only `eusam-backend`. Restart `eusam-worker` too if background jobs (course generation) use the changed values.

## 4. Check and close

1. Run `scripts/verify_production.sh`.
2. Check `/api/v1/admin/health/`: the probe returns ok at its next run.
3. Write down: time, cause, env names changed (never values), who approved.
