# Release DATE

From: FROM_SHA
To: TO_SHA

## Pull requests

- #NUMBER Title

## New migrations

- backend/api/APP/migrations/NNNN_name.py

## Changed .env.example variable names (names only, no values)

- added or changed: NAME

## Evidence

Paste command output. Names and counts only. No keys, no tokens, no emails.

| Step | Command | Result (PASS or FAIL) | Where the output is |
| --- | --- | --- | --- |
| Backup before deploy | owner-run | | backup id |
| Staging deploy and tests | | | |
| Release gate profile (P00-S2-T01) | | | |
| scripts/verify_production.sh | `bash scripts/verify_production.sh` | | |
| scripts/post_deploy_verify.sh | `bash scripts/post_deploy_verify.sh` | | |
| Synthetic checks | `manage.py run_synthetic_checks` | | |
| 24 h watch | `bash scripts/release_watch.sh 24` | | |

## Staging

Date, sha, result.

## Production sha

## Rollback

Previous sha and backup id. Rollback tested: yes or no.

## Verified by

## Known issues

## Owner decisions

List each decision as: question, default taken, owner may change (yes or no), answer and date.

- Question:
  - Default taken:
  - Answer:
