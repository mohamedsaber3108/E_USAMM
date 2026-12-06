# Runbook: compose cutover (DRAFT, not run)

Source: `docs/decisions/ADR-P12-001-docker-cutover.md`. That ADR is **proposed**. Default taken, owner may change: do not cut over now. Nothing in this file has been run. Do not start it without the owner's yes (owner input O4 in `docs/decisions/P12-SLICE1-PLAN.md`, section 6).

## 0. Facts

- Live today: systemd unit `eusam-backend.service` (gunicorn on 127.0.0.1:8002), host PostgreSQL database `eusam_db`, host Redis, nginx web root `/var/www/eusam` (ADR-P12-001, Context).
- `docker-compose.yml` is **idle**. It serves no traffic and its database (`eusam_production`) is a test database. This runbook and its PR do **not** edit `docker-compose.yml`.
- No rq worker unit is installed on the host yet. One is proposed in PR 205.
- Chosen option in the ADR: stay on systemd. This runbook is the plan for the other option (copy the data into the compose stack, run in parallel, then switch). The option that reuses the host database is not taken (ADR-P12-001, Decision).

## 1. Gates (all must be true before step 1)

1. The owner said yes, and named a low-traffic time window.
2. A release with all flags off is live and verified (`scripts/verify_production.sh` is green).
3. A fresh dump of `eusam_db` exists, in custom format, and was read back with `pg_restore --list`. Its path and size are written in the deploy log.
4. Row counts of 5 big tables are recorded (users, courses, orders, enrolments, `django_migrations`).
5. Free disk space fits two copies of the data. The host disk was seen at 95 to 96% full (ADR-P09-004, quoted by ADR-P12-001). If it does not fit, stop and ask the owner.
6. The previous deployed SHA is written down.
7. The path of the live media folder is named by the owner (open input O8, ADR-P12-001 step 3). Do not guess it.
8. Host memory is checked first (`free -m`). The compose stack adds more processes to a small host.

## 2. Steps

1. **Prepare.** Build the images from the exact release SHA with the `GIT_SHA` build argument set. Use a separate compose project name and different host ports for the test run, so nothing collides with port 8002. Check that nothing holds port 3000 first (not checked).
2. **Load the data.** Dump `eusam_db`. Restore the dump into a **new** volume for the compose database (never the old volume). Compare the row counts and the newest migration of each app. They must match.
3. **Media.** Copy the media files into the `backend-media` volume. Count files before and after.
4. **Parallel run.** Start the compose backend on 127.0.0.1:8003 with the restored data. Live traffic still goes to 8002. On the copy: flags off, mail backend set to console, no payment calls. Run `scripts/verify_production.sh` and the synthetic checks (ADR-P12-003) against 8003. Write tests use a test account on the copy only.
5. **Freeze and delta.** In the agreed window, put the site in maintenance (nginx answers 503 for writes). Drain the job queue first, because the compose stack has its own Redis and queued jobs on the host Redis are lost at the switch. Take a final dump. Restore it into a fresh compose database volume. Run migrate. Compare counts again.
6. **Switch.** Point nginx `/api/` to the compose backend port. Reload nginx after a config test. Stop `eusam-backend.service`, but do not disable it and do not delete it.
7. **Verify.** Run `scripts/verify_production.sh` and the synthetic checks. Watch for 24 hours.

## 3. Undo

Before the switch (steps 1 to 5): nothing live changed. Stop the compose project. Remove nothing.

After the switch:

1. Take a dump of the compose database first and keep it.
2. Point nginx `/api/` back to 127.0.0.1:8002. Test the nginx config, then reload.
3. Start `eusam-backend.service`.
4. Run `scripts/verify_production.sh`.
5. Writes made to the compose database after the switch are not in `eusam_db`. List orders and payments from that window with a read-only query. Decide with the owner which writes to replay.

Never drop, rename or write `eusam_db` in this plan. Keep all dumps for at least 30 days. Sessions held in the database move with the dump. Sessions held in Redis do not (not checked which one is used).

## 4. Stop and ask

- No room on disk for the copy: stop and ask the owner. This is the only case where the plan could become an irreversible data move (hard stop 1 in the owner order, section 6).
- Any count differs after a restore: stop. Do not switch.
- Verification fails after the switch: do the undo block at once, then report.
