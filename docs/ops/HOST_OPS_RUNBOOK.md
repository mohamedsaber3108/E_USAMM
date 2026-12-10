# Host ops runbook (RQ-092, P12 T13)

Owner-run, on the live host. Nothing here was run by the build agent.
The host runs systemd units and a Python venv: `eusam-backend`, `eusam-rq-worker`, `eusam-rq-email-worker`. Code is in the repo folder; the deploy scripts are in `deploy/`.
Related: `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md` (deploy), `docs/ops/BACKUP_RESTORE_DRILL.md` (the Docker drill), `deploy/systemd/README.md` (units).

Every block below is for pasting into your SSH session. Each block checks first and prints `STOP:` if a check fails. None of them closes your session. After a `STOP:` line, do not paste the next block. Read the line, fix the cause, run the same block again.

## 0. Values you fill in

| Name | Meaning | Where to read it |
|---|---|---|
| `REPO` | The repo checkout folder on the host | The prune unit uses `/home/ubuntu/.openclaw/workspace-architect/E-USAM`. OWNER: check this is the real folder. |
| `DB_NAME` | The production database name | Default is `eusam_db` (see `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`, section F). OWNER: check with `grep POSTGRES_DB` on the backend env file, which is named in `systemctl cat eusam-backend`. Do not print other lines of that file. |
| `DUMP_DIR` | Folder for dumps, owned by your user | `/home/ubuntu/eusam-backups`. The prune timer uses the same folder. |

## 1. Check the three units

```
for u in eusam-backend eusam-rq-worker eusam-rq-email-worker; do
  if systemctl is-active --quiet "$u"; then echo "OK $u is active"; else echo "STOP: $u is not active. Run: sudo systemctl status $u"; fi
done
```

Expected: three `OK` lines. A `STOP` for `eusam-rq-email-worker` means mail jobs wait in Redis and nothing is sent. See `deploy/systemd/README.md`.

## 2. Database backup (before every deploy)

The live database is on the host Postgres, not in Docker (`docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md:41`, `:147`; `deploy/release/journey_pilot_v1.sh:95` dumps the same way). The container `eusam-db` named in `docs/ops/BACKUP_RESTORE_DRILL.md` is the idle Docker test DB. The block checks that the host has the database and prints `STOP:` if it does not.

`pg_dump` runs as the `postgres` user. The dump file is written by your own shell, so your user owns it. No `sudo` folder is needed.

```
REPO=/home/ubuntu/.openclaw/workspace-architect/E-USAM
DB_NAME=eusam_db
DUMP_DIR=/home/ubuntu/eusam-backups
DUMP_FILE="$DUMP_DIR/eusam-$(date -u +%Y%m%dT%H%M%SZ).dump"
if [ ! -d "$REPO" ]; then echo "NOTE: REPO folder $REPO not found. The backup does not need it. Fix REPO before sections 3 to 7."; fi
if ! mkdir -p "$DUMP_DIR"; then
  echo "STOP: cannot create $DUMP_DIR."
elif ! sudo -u postgres psql -Atc "select 1 from pg_database where datname='$DB_NAME'" 2>/dev/null | grep -q 1; then
  echo "STOP: database $DB_NAME not found in the host Postgres. The repo says the live DB is on the host (docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md:41). The container eusam-db is the idle Docker test DB. Do not dump it as production. OWNER: check where the live DB runs."
elif ! sudo -u postgres pg_dump -Fc "$DB_NAME" > "$DUMP_FILE"; then
  echo "STOP: pg_dump failed for $DB_NAME. Do not deploy. A partial file may be at $DUMP_FILE: remove it by hand."
elif [ ! -s "$DUMP_FILE" ]; then
  echo "STOP: the dump file is empty. Do not deploy."
elif ! pg_restore -l "$DUMP_FILE" > /dev/null; then
  echo "STOP: the dump is not readable. Do not deploy."
else
  echo "OK backup $DUMP_FILE $(stat -c %s "$DUMP_FILE") bytes"
fi
```

Write the printed path and size in your deploy log. The deploy script also checks the backup record in the admin (`BACKUP_MAX_AGE_DAYS`, default 2 days).
Prune keeps the newest file always, so a broken newest file hides older good ones. Do not leave a failed partial file in the folder.

## 3. Restore drill for one dump

This proves the dump restores. It uses `deploy/restore_drill_dump.sh`, which starts a throwaway Postgres in Docker with no network and never touches the live database. Rule from `docs/decisions/ADR-T1-001-staging-host-waits-for-owner.md`: never restore into the production Postgres instance.

```
REPO=/home/ubuntu/.openclaw/workspace-architect/E-USAM
DUMP_FILE=FILL_IN_FULL_PATH_OF_THE_DUMP_FROM_SECTION_2
if ! command -v docker > /dev/null; then
  echo "STOP: docker is not on this host. The drill needs it. Do not restore into the production database instead. Ask for a staging host (P12-S2-T01)."
elif [ ! -s "$DUMP_FILE" ]; then
  echo "STOP: set DUMP_FILE to a real dump path. Replace FILL_IN_FULL_PATH_OF_THE_DUMP_FROM_SECTION_2 with the path printed in section 2."
else
  if bash "$REPO/deploy/restore_drill_dump.sh" --dump "$DUMP_FILE" --dry-run; then
    bash "$REPO/deploy/restore_drill_dump.sh" --dump "$DUMP_FILE"
  else
    echo "STOP: the dry run refused. Read the REFUSE line above. Do not run the real drill."
  fi
fi
```

Read the last line: `SUMMARY|RESULT=PASS` is a pass. Exit code 3 means it refused (low disk, no docker). The host disk was 96% full once: the script needs about 3 times the dump size plus 2 GB free. If it refuses, free space first.
Record the result on the admin backup page.

## 4. Turn on one flag (progressive enable)

`deploy/flag_enable_progressive.sh` sets ONE flag to `true` in the flags env file, restarts `eusam-backend`, checks health 5 times, and puts the old value back if a check fails. It refuses any name with `PAYMENT` in it.

Before the first use:
- OWNER: check the flags file exists. Default path is `/etc/eusam/flags.env`. Check that `systemctl cat eusam-backend` lists it as an `EnvironmentFile=`. If it does not, the restart will not read the flag.
- The script switches a flag fully on. Staff-only and 10% steps need a rollout setting inside the app (P06 T5). OWNER: check which setting holds the percentage before you rely on staged steps.

```
REPO=/home/ubuntu/.openclaw/workspace-architect/E-USAM
export FLAGS_FILE=/etc/eusam/flags.env
FLAG=FILL_IN_ONE_FLAG_NAME_IN_UPPER_CASE
if [ ! -f "$FLAGS_FILE" ]; then
  echo "STOP: $FLAGS_FILE not found. Edit the FLAGS_FILE line to the real path, or create the file first."
elif [ "$FLAG" = "FILL_IN_ONE_FLAG_NAME_IN_UPPER_CASE" ]; then
  echo "STOP: replace FILL_IN_ONE_FLAG_NAME_IN_UPPER_CASE with one flag name, for example the one in your release report."
elif bash "$REPO/deploy/flag_enable_progressive.sh" "$FLAG" --dry-run; then
  echo "OK dry run done. Read the PLAN lines, then run again without --dry-run."
else
  echo "STOP: the dry run refused. Read the lines above. Do not apply."
fi
```

The script reads the path from `FLAGS_FILE` (`deploy/flag_enable_progressive.sh:13`, `:37`). Edit the `export FLAGS_FILE=` line to the real path. To apply, run the same script line without `--dry-run`, in the same session so `FLAGS_FILE` is still set. Read the SUMMARY. Look at the site. Wait. Only then run the next flag. Never two at once.
If the script ends with `FAIL (switched back)`, the old value is restored and the backend restarted. Run `sudo systemctl status eusam-backend` to confirm.
To turn a flag off by hand: set it to `false` in the flags file and restart `eusam-backend`.

## 5. Dump prune timer

`deploy/systemd/eusam-prune.timer` runs `deploy/prune_old_files.sh` daily at 04:30 UTC. It keeps the newest 14 files named `eusam-*.dump` in `/home/ubuntu/eusam-backups` and never removes the newest one. Removed files cannot be brought back.

Look first (plan only, removes nothing):

```
REPO=/home/ubuntu/.openclaw/workspace-architect/E-USAM
if [ ! -d /home/ubuntu/eusam-backups ]; then
  echo "STOP: /home/ubuntu/eusam-backups does not exist. Run section 2 first."
else
  bash "$REPO/deploy/prune_old_files.sh" --dir /home/ubuntu/eusam-backups --pattern 'eusam-*.dump' --keep 14
fi
```

Install the timer (OWNER: check the `ExecStart=` path in `deploy/systemd/eusam-prune.service` matches `REPO` above, and that the backup job writes `eusam-*.dump` into that folder):

```
REPO=/home/ubuntu/.openclaw/workspace-architect/E-USAM
if [ ! -f "$REPO/deploy/systemd/eusam-prune.service" ] || [ ! -f "$REPO/deploy/systemd/eusam-prune.timer" ]; then
  echo "STOP: the unit files are not in $REPO/deploy/systemd/. Check REPO and the checked-out commit."
elif sudo cp "$REPO/deploy/systemd/eusam-prune.service" "$REPO/deploy/systemd/eusam-prune.timer" /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now eusam-prune.timer; then
  systemctl list-timers eusam-prune.timer
else
  echo "STOP: the install failed. Nothing else was changed. Read the error above."
fi
```

Undo: `sudo systemctl disable --now eusam-prune.timer`, remove the two files from `/etc/systemd/system/`, then `sudo systemctl daemon-reload`.

## 6. After a release: 24 hour watch

Run `scripts/release_watch.sh` (see its header for arguments) after each deploy and again at the end of the 24 hours. Also read `sudo journalctl -u eusam-backend -n 100`, `sudo journalctl -u eusam-rq-worker -n 50`, and the admin System Health page (worker count, queue, failed jobs).
Write the result in the release report (`docs/releases/RELEASE_<date>.md`).

## 7. Roll back

Use `deploy/rollback.sh` as its header says: dry run first, then `--apply`. It needs `DEPLOY_EXPECTED_HOST` set to the output of `hostname`, or it refuses (`deploy/rollback.sh:144`). Form: `DEPLOY_EXPECTED_HOST=$(hostname) REPO/deploy/rollback.sh PREVIOUS_FULL_SHA` (dry run), then the same with `--apply`. It also reads `DEPLOY_REPO_DIR` if your checkout is elsewhere. It restores code only. Migrations are not reversed. The database backup from section 2 is the data rollback. Read the header of `deploy/rollback.sh` before you use it. After a rollback, run `git -C /home/ubuntu/.openclaw/workspace-architect/E-USAM checkout main` (your REPO folder) before the next deploy, or `deploy/deploy.sh` refuses.

## Not checked

- No block was run on a host. The syntax was read, not executed.
- The live Postgres is on the host per the repo docs. Not confirmed on the live host. Section 2 checks and prints `STOP:` if the database is missing there.
- The flags file path and the rollout percentage setting were not checked.
- The `REPO` path comes from the prune unit and was not confirmed.
