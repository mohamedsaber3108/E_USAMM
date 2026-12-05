# Backup restore drill

Script: `deploy/backup_restore_drill.sh`. Decision: ADR-P09-003 (RPO 24 h and RTO 4 h are proposals until the owner approves them).

The owner runs this on the host, once per quarter. It proves a dump can be restored. It does not touch the live database.

## What it does

1. Checks free disk space. Refuses if too low.
2. Takes a `pg_dump` from `eusam-db` (read-only), or uses the newest file in a folder you name.
3. Checks the dump is not empty.
4. Starts a throwaway Postgres container named `eusam-drill-<time>` (no network, no port) and restores into it.
5. Counts rows in `users_user` and `courses_course`, restored and live (SELECT only).
6. Prints RTO (time taken) and RPO (age of the dump).
7. Removes only that container, and the dump it took (unless `--keep-dump`).

It never reads or prints `.env.production`. The live container reads its own env inside docker.

## Before you run

- Disk: the host was 96% full. The script needs about 3 times the live database size plus 2 GB free, in the dump folder and in the docker data folder. If not, it stops with exit 3. Free space first.
- The image `postgres:15-alpine` must already be on the host (it is the `eusam-db` image). The script never pulls.
- Run it off-peak. The dump reads the live database.

## Steps

1. See the plan, no docker is run:

```
bash deploy/backup_restore_drill.sh --dry-run
```

2. Run the drill with a fresh dump:

```
bash deploy/backup_restore_drill.sh
```

3. Or test your real nightly dump. This is the better RPO test, because the dump age is real:

```
bash deploy/backup_restore_drill.sh --use-latest <folder with your dumps>
```

OWNER: check where the real backup tool writes dumps. It is not in the repo. Dumps must be `pg_dump -Fc` (custom format).

4. Record the result with the restore-test form on the admin backup page.

Other env names: `DRILL_DUMP_DIR`, `DRILL_TABLES`, `DRILL_MIN_FREE_MB`, `DRILL_RPO_HOURS`, `DRILL_RTO_MINUTES`, `DRILL_LIVE_CONTAINER`, `DRILL_IMAGE`. See the header of the script.

## Expected output (shape)

```
DRILL === start ===
DRILL free space at <dir>: <n> MB, need <n> MB
DRILL dump ok: <bytes> bytes
DRILL starting throwaway container eusam-drill-<time>
DRILL restore took <n> s
DRILL row counts (table: restored / live)
DRILL   users_user: <n> / <n>  ok
DRILL   courses_course: <n> / <n>  ok
DRILL RPO (dump age): <s> s = <h> h. Target 24 h.
DRILL RTO (this drill, start to counts): <s> s = <m> min. Target 240 min.
DRILL === PASS ... ===
DRILL removed container eusam-drill-<time>
```

Exit code 0 is pass, 1 is a failed drill, 2 is a bad argument, 3 is a refusal (disk or live container down).

Note: with a fresh dump the RPO line reads about 0 s. That is the dump you just took, not your nightly backup. Use `--use-latest` to measure the real RPO. The RTO here is the restore on this host for this data size. A real recovery adds your own steps (stop app, switch, check).

## On failure

| Message | Do this |
|---|---|
| REFUSE: not enough free space | Free disk space. Run again. Nothing was changed. |
| REFUSE: container eusam-db is not running | Check `docker ps`. This is a live problem, not a drill problem. |
| FAIL: dump is empty | The backup step is broken. Treat as an incident: no valid backup. Fix the backup tool, then re-run. |
| FAIL: could not start the throwaway container | The image is missing on the host. Do not pull on a full disk without checking space. |
| FAIL: pg_restore failed | The dump is bad or not custom format. Try the previous dump with `--use-latest`. If all fail, treat as an incident. |
| table MISSING or empty in the restore | The dump is incomplete, or a table name differs. Check the real name and set `DRILL_TABLES`. |
| restore has more rows than live | Stop. Something is wrong with the live read or the table name. Do not trust the result. |
| RPO or RTO over target | Not a script fault. Talk about the backup schedule or the host size. |

If the script stops half way, the cleanup still runs. If it was killed hard, list leftovers and remove them by hand:

```
docker ps -a --filter name=eusam-drill-
docker rm -f <name that starts with eusam-drill->
```

Only remove names that start with `eusam-drill-`. Never remove `eusam-db`.

Leftover dumps are in `$HOME/eusam-drill/` (or `DRILL_DUMP_DIR`).

## Test

```
bash deploy/tests/test_backup_restore_drill.sh
```

It uses a fake `docker` on PATH. It checks syntax, dry-run, refusal on low disk, empty dump, empty restored table, and that nothing runs against `eusam-db` except reads.

## Not covered

- Real Postgres behaviour is not tested in CI. The first real run is the owner's.
- Only two tables are counted. Add more with `DRILL_TABLES`. Table names `users_user` and `courses_course` come from Django defaults and were not checked against a live database.
- It does not write the `BackupRecord`. ADR-P09-003 keeps that manual for slice 1.
