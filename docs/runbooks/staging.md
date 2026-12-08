# Runbook: stand up staging

Status: ready to follow once the owner chooses a host (P12-S2-T01, see
`docs/decisions/ADR-T1-001-staging-host-waits-for-owner.md`). Do not create a server without that choice.
Never print or commit secret values. Names only.

## Rules

- Staging has its own host, its own database name, its own service unit and its own web root.
- Nothing here touches production. If a name looks like production, stop.
- All feature flags start off. Payments stay off. Mail goes to a sink address.
- Data is a copy of a production dump. It holds learner data, so the staging host is private
  (login or IP allow-list) and the copy is removed when the test is over.

## 1. Host (owner)

OWNER: choose the staging host and say where it runs. Record its name and the production host name.

## 2. Code and env file

1. Check out the repo on the staging host, branch main.
2. Copy `deploy/staging.env.example` to a root-only file outside the repo. Fill every name with a
   staging-only value. `STAGING_DB_NAME` must contain `staging` or `stg`.
3. Create the staging service unit with a name that is not `eusam-backend`, for example
   `eusam-backend-staging`. Point it at that env file.

## 3. Database: restore a copy of the production dump

1. Take the dump on production with the normal backup procedure (see `docs/runbooks/database-issue.md`).
2. Copy the dump file to the staging host over a private channel.
3. Create an empty database named by `STAGING_DB_NAME` and a separate database user.
4. Restore the dump into that database only. Check the connection name first: it must be the staging name.
5. Scrub or replace learner contact data if the owner asks for it (OWNER: decide).
6. Run the migration plan, then migrate, with the staging env: `manage.py migrate --plan`, then `manage.py migrate --noinput`.

Check: `manage.py showmigrations` shows no unapplied migration, and the database name printed is the staging one.

## 4. Flags off

Confirm in the env file and in the admin flags page: payments off, sandbox staff-only on,
AI caps low, no real mail. A flag turned on for a test is turned off again after.

## 5. Deploy to staging

Dry-run first. It prints steps and changes nothing:

```
DEPLOY_MODE=staging DEPLOY_EXPECTED_HOST=<staging-host> DEPLOY_PRODUCTION_HOST=<production-host> STAGING_DB_NAME=<staging-db> DEPLOY_BACKEND_UNIT=<staging-unit> deploy/deploy.sh <40-char SHA>
```

You should see `STEP a2s: staging guard ok`. Then add `--apply` for the real run.

The guard stops the run (exit 3 in dry-run, exit 1 with `--apply`) when:

| Check | Refused value |
|---|---|
| Host | the production host name |
| Database | `eusam_db`, `eusam`, `eusam_prod`, `eusam_production`, `PRODUCTION_DB_NAME`, or any name without `staging` or `stg` |
| Unit | `eusam-backend` |
| Web root | `/var/www/eusam` |

In staging mode the backup-record check is skipped, because the database is a copy.

## 6. Smoke

Run the post-deploy gate against the staging URL:

```
E2E_BASE_URL=<staging-url> bash scripts/post_deploy_verify.sh
```

You should see PASS or SKIP per step and a final summary line. Any FAIL means staging is not good.
Test accounts for each role are env names `E2E_<ROLE>_EMAIL` and `E2E_<ROLE>_PASSWORD`.

## 7. Before a production release

For each release that adds a migration: deploy the exact SHA to staging, run the smoke, and
write the result in the release notes. Only then deploy to production with the normal sheet.

## Undo

Staging is separate. To undo, stop the staging unit and drop nothing on production. Remove the
staging database copy when the owner says the test is done (OWNER: approve the removal).
