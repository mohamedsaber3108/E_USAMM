# ADR-P12-001: Docker compose cutover (planned, not done)

Status: proposed (docs only). Default taken, owner may change: do not cut over now.

## Context
Production runs on the systemd unit `eusam-backend.service` (gunicorn on 127.0.0.1:8002, `.venv`, host Postgres DB `eusam_db`, host Redis, nginx root `/var/www/eusam`). The compose stack in the same folder (`docker-compose.yml`: db `postgres:15-alpine` named `eusam_production`, redis, backend on 8000, worker, frontend on 3000) serves no traffic. Its DB is a test DB. The runbook (section 0) says both models exist and the live one must be found first. It was found: systemd.

The compose file has what systemd lacks: a worker service, a Redis inside the stack, a health check, and a build arg `GIT_SHA`. A cutover gives one reproducible image and a worker. It also moves data. This ADR sets the plan. A cheaper path to the same gains is ADR-P12-002 (worker unit) and P12 T1 (commit stamp), which need no data move.

## Options
1. Stay on systemd. Add the worker unit and the commit stamp. No data move.
2. Cut over to compose with a one-time data move and a parallel run.
3. Cut over to compose, re-using the host Postgres (no data move).

## Decision
Option 1 now. Option 2 stays the plan if the owner asks for it. Option 3 is not taken: a container reaching the host DB needs a published DB port or host networking, and the compose file has its own `db` service.

## Cutover plan (option 2, only after owner yes, O4)
Gates before step 1: a release with all flags off is live and verified; a fresh dump is made and read back with `pg_restore -l`; `pg_dump` size and the row counts of 5 big tables are recorded; disk has room for two copies (the host disk was seen at 95 to 96% full, ADR-P09-004); the previous sha is recorded.

1. **Prepare.** Build the images from the exact release sha with `GIT_SHA` set. Do not start the stack's `frontend` on port 3000 on the host if nginx or another service holds it (not checked). Use a separate compose project name and different host ports for the test run, so nothing collides with 8002.
2. **Load the data.** Dump `eusam_db` (custom format). Restore into the compose `db` volume (a new volume, never the old one). The compose DB name is `eusam_production`; the restore maps names. Compare row counts of the same 5 tables, and the newest migration per app. Users, courses, orders, enrolments, and `django_migrations` must match.
3. **Media.** Copy media files into the `backend-media` volume (the live media path is not known: owner to name it, O8). Count files before and after.
4. **Parallel run.** The compose backend runs on 127.0.0.1:8003 with the restored data. The synthetic runner (ADR-P12-003) and `verify_production.sh` run against it. Live traffic still goes to 8002. This copy is read-only for users: no payment, no email. Set flags off and the mail backend to console. A write test goes only to a test account on the copy.
5. **Freeze and delta.** Pick a low-traffic window. Put the site in maintenance (nginx returns 503 for writes). Take a final dump. Restore it over the compose DB (fresh volume again). Run migrate. Compare counts.
6. **Switch.** Point nginx `/api/` to the compose backend port and `root` to the compose frontend or to `/var/www/eusam` (unchanged). Reload nginx. Stop writes to the old DB: stop `eusam-backend.service` but do not disable it or delete it.
7. **Verify.** Run `verify_production.sh` with the expected sha and the synthetic runner. Watch 24 hours (`release_watch`).

## Rollback
Before the switch (steps 1 to 5): nothing live changed. Stop the compose project. Remove nothing.
After the switch: re-point nginx to 127.0.0.1:8002, start `eusam-backend.service`, reload nginx, run `verify_production.sh`. Data written to the compose DB after the switch is not in `eusam_db`. To keep it, dump the compose DB first and decide with the owner which writes to replay. Orders and payments written in that window are listed by a read-only query before any replay. The old DB `eusam_db` is never dropped, renamed or written by this plan. The dumps are kept for at least 30 days.

## Consequences
Compose adds one more thing to run on a host with low memory and disk. The stack has its own Redis, so queued jobs on the host Redis are lost at the switch unless the queue is drained first (step 5). Cached data is not moved. Sessions: Django sessions in the DB move with the dump; sessions in Redis do not (not checked which one is used).

HARD STOP from the owner order, section 6: an irreversible data migration with no additive option. This plan has an additive option (a copy, with the old DB kept), so it is not a hard stop. If the copy step cannot be done for lack of disk, stop and ask.
