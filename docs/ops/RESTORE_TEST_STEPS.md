# Restore test: steps for the owner

Run these on the LIVE server, one line at a time. Paste one line, wait, read the answer, then paste the next.
Nothing here touches the live database. The test restores a backup file into a throwaway box (a Docker container with no network). The script deletes that box when it ends.

Scripts used: `deploy/restore_drill_dump.sh` (the one this page runs). `deploy/backup_restore_drill.sh` is NOT used here: it reads a Docker container named `eusam-db`, and the live database is on the host Postgres (see `docs/ops/HOST_OPS_RUNBOOK.md`, section 2).

Usage line of the script (from its header):

```
deploy/restore_drill_dump.sh --dump /path/to/file.dump [--tables "users_user courses_course"] [--expect /path/counts.txt] [--dry-run]
```

It has a real `--dry-run`. We use only `--dump` and `--dry-run`.

## Step 0. Check you are on the right server

The server is `ip-172-31-34-239` (EC2, named in `docs/ops/DEPLOY_PLAYBOOK.md`). Good answer: the first line prints `ip-172-31-34-239`.

```
hostname
```

```
ls /home/ubuntu/.openclaw/workspace-architect/E-USAM/deploy/restore_drill_dump.sh
```

Good answer: the path is printed back. If you see `No such file`, or the name is different: STOP. Send the output to the Lead.

## Step 1. Check free disk, and find the backup file

The test needs free space of 3 times the backup size plus 2048 MB (2 GB). The script checks this itself and stops with REFUSE if it is too low.

```
df -h /home
```

```
ls -lht /home/ubuntu/eusam-backups
```

Good answer: a list of files like `eusam-20261222T010000Z.dump`, newest on top, size above 0. Write down the name of the top file.
If the folder is missing or empty: STOP. Make a backup first with section 2 of `docs/ops/HOST_OPS_RUNBOOK.md`.

## Step 2. Dry run (changes nothing)

Replace `BACKUP_FILE_NAME` with the name from step 1 (this is the only place you type something).

```
/home/ubuntu/.openclaw/workspace-architect/E-USAM/deploy/restore_drill_dump.sh --dump /home/ubuntu/eusam-backups/BACKUP_FILE_NAME --dry-run
```

Good answer: starts with `=== DRY RUN. No docker command, no file write. ===` and then lines `PLAN 1` to `PLAN 5`. No errors.
If you see `unknown argument` or `--dump is required`: STOP. Send the output to the Lead.

## Step 3. Check that Docker and the test image are there

```
docker image ls postgres:15-alpine
```

Good answer: one line for `postgres` with tag `15-alpine`. The script never downloads it. If the list is empty: STOP. Tell the Lead.

## Step 4. The real test

Same line as step 2, without `--dry-run`. It takes a few minutes.

```
/home/ubuntu/.openclaw/workspace-architect/E-USAM/deploy/restore_drill_dump.sh --dump /home/ubuntu/eusam-backups/BACKUP_FILE_NAME
```

Good answer: the last lines look like this:

```
SUMMARY|PASS dump present ...
SUMMARY|PASS free disk ...
SUMMARY|PASS throwaway database ready
SUMMARY|PASS dump listing readable
SUMMARY|PASS pg_restore finished
SUMMARY|PASS rows users_user=...
SUMMARY|PASS rows courses_course=...
SUMMARY|RESULT=PASS
```

and before them `removed container eusam-drill-...`.

## Stop line

If the last line is NOT `SUMMARY|RESULT=PASS`: do not deploy. Copy all the output and send it to the Lead.
`RESULT=REFUSED` means nothing ran (low disk or no Docker). `RESULT=FAIL` means the backup did not restore.

## Step 5. Check nothing was left behind

```
docker ps -a --filter name=eusam-drill-
```

Good answer: only the title line, no container. If a container is listed, send its name to the Lead. Do not delete anything yourself.

## Step 6. Record it

Write down: the backup file name, the date, and `RESULT=PASS`. Also enter it on the admin backup page.
