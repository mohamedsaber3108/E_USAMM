# ADR-P12-005: Deploy model, commit stamp and backup gate

Status: proposed (docs only). Default taken, owner may change.

## Context
Three deploy paths exist on paper: the repo scripts `deploy/deploy.sh` and `deploy/rollback.sh` (systemd, one unit), the owner's paste block `DEPLOY_RELEASE_1_v5.md` (systemd, dump with `pg_dump`, flag checks, web-root rsync with delete, rollback with a printed DB restore), and compose (idle). The Lead verified that production is systemd. The scripts and the v5 block differ on three points:

| Point | `deploy.sh` | v5 block |
|---|---|---|
| Backup proof | newest ok `BackupRecord` under 2 days | real `pg_dump -Fc`, read back with `pg_restore -l` |
| Frontend publish | `rsync -a` without delete, optional dir | `rsync -a --delete` to `/var/www/eusam`, after a dated copy |
| Commit proof | TODO, health has no commit on this model | compares health commit and git HEAD with the tag sha (WARN if health is empty) |

`/api/v1/health/` already returns `commit` (from env `GIT_SHA` or file `backend/.git_sha`) and `migrations_pending`. On the systemd model neither source is set by the unit or by `deploy.sh`, so the commit is probably "unknown" (not seen on the host).

## Decision
1. **Systemd is the deploy model.** All repo tooling targets it. Compose is idle (ADR-P12-001).
2. **Commit stamp.** `deploy.sh` writes `backend/.git_sha` after the ff-merge. No change to `core/views.py`. The health compare in `deploy.sh` uses the first 7 characters, like the endpoint. `verify_production.sh` takes the expected sha as an optional argument.
3. **Backup gate.** The rule is the v5 rule: a dump file that is not empty and is read back with `pg_restore -l`. The `BackupRecord` check stays as a second check. Moving the dump step into `deploy.sh` is not in slice 1 (it needs `sudo -u postgres`, whose method on the host is not known). Until then the owner's paste block is the way to deploy with a dump, and the deploy log must record the dump file name and size.
4. **Frontend publish.** Keep both behaviours as they are. A later ADR can unify them after one release on the repo script.
5. **Flags.** The 13-flag check stays in the paste block. A repo command that prints flag names and PASS or FAIL (never values) is a slice 2 task. Flags: payments off, MFA, AI vault, promo engine, order ref, sim engine, journey, public library, card quality, publish floor mode.
6. **Staging.** None exists in the repo. Reports say "staging: none" until the owner names one (O1). With no staging, the rule is: flags off, backup first, verify, roll back on any FAIL.
7. **Migrations on rollback.** Code rollback never reverses migrations. This stays. Migrations must be additive so old code runs on the new schema (v5 relies on that). A DB restore needs the typed word and a fresh dump first.

## Consequences
Two ways to deploy remain until slice 2. The deploy log is the single record of sha, dump and result.

## Rollback
Each task is a normal PR. `git revert` of the PR restores the old scripts. The `.git_sha` file must be git-ignored (a grep of `.gitignore` and `backend/.gitignore` for it found nothing, so T1 adds the entry); `deploy.sh` refuses a tree with changed tracked files, and an untracked file does not trigger that check.
