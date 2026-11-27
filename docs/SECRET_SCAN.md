# Secret scan of full git history (paths only)

Scope: every commit reachable from every remote branch (`git log --all`), repo at `main` = `9a69a5c`. Date: 2026-11-26.
Method: `git log --all -G '<regex>' --format=%h --name-only`. Only commit ids and file paths were read. No file content was opened for any hit, and no matched value is written here.

A "hit" means the regex matched a changed line in that commit. A hit is NOT proof of a real secret. Docs often hold example keys. Nobody has checked the hits by eye (on purpose), so each one is **unverified**.

## Summary

| Pattern | Commits hit | Files hit |
|---|---|---|
| `AKIA[0-9A-Z]{16}` (AWS access key id) | 8 | 12 paths (see below) |
| `-----BEGIN [A-Z ]*PRIVATE KEY` | 0 | 0 |
| `ghp_[A-Za-z0-9]{20,}` | 0 | 0 |
| `github_pat_` | 0 | 0 |
| `sk-[A-Za-z0-9]{20,}` | 0 | 0 |
| `xox[baprs]-` | 0 | 0 |
| `(SECRET_KEY\|PASSWORD\|API_KEY\|TOKEN)\s*=\s*['"][^'"]{8,}` | 1 | 5 |
| File names `.env*`, `*.pem`, `*.key`, `*id_rsa*` ever added | 2 | 3 (1 is `backend/.env.example`, a template) |

## Hits: AWS access key id pattern

| Commit | File path | Still in `main`? |
|---|---|---|
| d376f12 | AUDIT_2026-09/06_CONFLICTS_AND_BUGS.md | yes |
| d376f12 | docs/DEPLOYMENT_SUMMARY.md | yes |
| 5c2b56a | DEPLOYMENT_SUMMARY_2026-08-11.md | yes |
| 5c2b56a | FINAL_FIX_SUMMARY_2026-08-11.md | yes |
| 5c2b56a | PLATFORM_RECOVERY_REPORT.md | yes |
| 0f650be | backend/.env.backup | no |
| 0f650be | backend/.env.development | no |
| 155cd78 | backend/.env.backup | no |
| 155cd78 | backend/.env.development | no |
| 7526b98 | DEPLOYMENT_SUMMARY.md | no (root copy gone; `docs/DEPLOYMENT_SUMMARY.md` exists) |
| 9980e3e | PROJECT_OVERVIEW.md | no |
| 026640d | PROJECT_OVERVIEW.md | no |
| c2193d4 | CORRECTED_AI_CONFIGURATION.md | no |
| c2193d4 | FINAL_CORRECTED_AUDIT.md | no |

Commits 155cd78 and 0f650be are reachable from 19 remote refs, including `main` (checked with `git branch -r --contains`). So the `.env.backup` and `.env.development` files are still in `main` history, although not in the `main` tree.

## Hits: generic assignment pattern (SECRET_KEY / PASSWORD / API_KEY / TOKEN = "...")

| Commit | File path | Still in `main`? |
|---|---|---|
| 155cd78 | DAY1_TASKS_NOW.md | no at root (a copy exists at `docs/DAY1_TASKS_NOW.md`, not checked) |
| 155cd78 | START_HERE_2WEEK_LAUNCH.md | no at root (a copy exists at `docs/START_HERE_2WEEK_LAUNCH.md`, not checked) |
| 155cd78 | backend/AUDIT_EXECUTIVE_SUMMARY.md | yes |
| 155cd78 | backend/TRANSLATION_ACTION_PLAN.md | yes |
| 155cd78 | backend/scripts/translate_courses_to_arabic.py | yes |

## Files named like secrets (ever added)

| Commit | File path | In `main`? |
|---|---|---|
| 155cd78 | backend/.env.backup | no |
| 155cd78 | backend/.env.development | no |
| 9ac5a2c | backend/.env.example | yes (template, names only) |

No `*.pem`, `*.key` or `*id_rsa*` file was ever added.

## What to do (rotate if real)

1. Someone with access opens each AWS-pattern hit and the two `.env.*` files in a safe place (not in chat) and decides: example text or real key.
2. If a key is real, treat it as leaked. Disable it in AWS IAM first, then create a new one, then store it in AWS Secrets Manager. Deleting the file or the commit does not make a leaked key safe.
3. Same for any real password or token from the generic-pattern hits.
4. Removing history needs a rewrite and force-push. That needs owner approval and is NOT part of this PR.
5. Add a secret scanner to CI later (proposal only).

## Not covered

- Secrets in a format no pattern matches.
- Binary files and `migrations.tar.gz` contents (not unpacked).
- Anything that exists only on GitHub and not in a fetched branch (forks, deleted branches, PR refs).
- The two scanned classes above were not read by a person. Hit counts may include harmless examples.
