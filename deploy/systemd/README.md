Do not run until the owner decides.

# systemd units

`eusam-rq-worker.service` runs the background job worker (queue `default`).
It uses the same user, folder, venv and settings as `eusam-backend.service`.
It reads `/etc/eusam/ai-vault.env` if that file exists (the leading `-` makes it optional).
The file is made on the host by the owner. Its values are never in this repo.
The env file mode is 0640, owned by root:ubuntu. The worker runs as `ubuntu`, so it can read the file and others cannot.

## Limits and hardening

- `MemoryHigh=768M`: above this the worker is slowed down, not killed.
- `MemoryMax=1G`: above this the worker is killed. `Restart=always` starts it again.
- `NoNewPrivileges=true`: the worker and its children cannot gain more rights.
- `PrivateTmp=true`: the worker gets its own private `/tmp`.

## Install (owner, on the live server)

1. Copy the file: put `deploy/systemd/eusam-rq-worker.service` into `/etc/systemd/system/` (needs sudo).
2. Tell systemd to re-read units: `sudo systemctl daemon-reload`.
3. Turn on start at boot: `sudo systemctl enable eusam-rq-worker`.
4. Start it now: `sudo systemctl start eusam-rq-worker`.
5. Check it: `sudo systemctl status eusam-rq-worker` shows "active (running)". Logs: `sudo journalctl -u eusam-rq-worker -n 50`.

Redis must be running first. The unit asks systemd to start it (`Wants=redis.service`).

## Undo

1. Stop it: `sudo systemctl stop eusam-rq-worker`.
2. Turn off start at boot: `sudo systemctl disable eusam-rq-worker`.
3. Remove the file `/etc/systemd/system/eusam-rq-worker.service`.
4. Re-read units: `sudo systemctl daemon-reload`.

The backend unit is not touched by any of these steps.

## Synthetic checks timer

`eusam-synthetic.service` runs `manage.py run_synthetic_checks` once and then ends (`Type=oneshot`).
`eusam-synthetic.timer` starts it 2 minutes after boot and then every 5 minutes.
It uses the same user, folder, venv and settings as the worker unit.
It needs `SYNTHETIC_BASE_URL` or `FRONTEND_URL` in the env file to know which site to check.
It reads two optional env files: `/etc/eusam/ai-vault.env` and `/home/ubuntu/.openclaw/workspace-architect/E-USAM/backend/.env` (DB and site variables). Values are never in this repo.
Before install, check which env file the backend really uses: `systemctl cat eusam-backend`. If it differs from the second path, edit that `EnvironmentFile=` line.
A run is stopped after 120 seconds (`TimeoutStartSec=120`). `ProtectSystem=full` makes `/usr`, `/boot` and `/etc` read-only for the run.

Install (owner, on the live server):

1. Copy both files from `deploy/systemd/` into `/etc/systemd/system/` (needs sudo).
2. Re-read units: `sudo systemctl daemon-reload`.
3. Turn on the timer and start it: `sudo systemctl enable --now eusam-synthetic.timer`. Do not enable the service itself.
4. Check it: `sudo systemctl list-timers eusam-synthetic.timer` shows the next run. Logs: `sudo journalctl -u eusam-synthetic -n 50`.

Undo:

1. Stop and turn off the timer: `sudo systemctl disable --now eusam-synthetic.timer`.
2. Remove both files from `/etc/systemd/system/`.
3. Re-read units: `sudo systemctl daemon-reload`.

## Email failure monitor timer

`eusam-email-monitor.service` runs `manage.py email_failure_monitor` once. `eusam-email-monitor.timer` starts it 5 minutes after boot and every 15 minutes.
It looks at the last hour of mail sent through the Gmail path. With at least 10 sends and more than 5% failed, it opens one critical row in the admin inbox and emails the owner through Django mail (SES). It alerts at most once an hour.
Env names (values only on the host): `EMAIL_FAILURE_ALERT_TO` (owner address; empty means inbox row only) and `EMAIL_FAILURE_MONITOR_ENABLED` (default on; `0` turns it off).
Same env files and user as the synthetic unit. Check the `EnvironmentFile=` paths the same way.

Install (owner, on the live server): copy both files into `/etc/systemd/system/`, run `sudo systemctl daemon-reload`, then `sudo systemctl enable --now eusam-email-monitor.timer`. Check: `sudo systemctl list-timers eusam-email-monitor.timer`; logs: `sudo journalctl -u eusam-email-monitor -n 50`.

Undo: `sudo systemctl disable --now eusam-email-monitor.timer`, remove both files, `sudo systemctl daemon-reload`.

Alternative with cron (the project also uses django-crontab in `CRONJOBS`): run `manage.py email_failure_monitor` every 15 minutes from the same folder and venv.
The monitor counts mail sent through Django mail (SES) when Gmail is not available, because those sends write the same log rows. It also alerts when there are 3 or more failures and no success in the hour.

## Email queue worker (not enabled by default)

All jobs that send email go on the rq queue `email`. `eusam-rq-worker.service` serves only `default`, so it never runs mail jobs.
`eusam-rq-email-worker.service` serves only `email`. Same user, folder, venv and env files; smaller memory limits.
Until the email worker runs, mail jobs wait in Redis and nothing is sent. Start the email worker before or with the deploy of this change.

Install (owner, on the live server): copy `eusam-rq-email-worker.service` into `/etc/systemd/system/`, run `sudo systemctl daemon-reload`, then `sudo systemctl enable --now eusam-rq-email-worker`. Check: `sudo systemctl status eusam-rq-email-worker`; logs: `sudo journalctl -u eusam-rq-email-worker -n 50`.
Queue check (read-only): `manage.py rq_queue_report` prints queued, failed and scheduled counts per queue and the job function names with counts.

Undo: `sudo systemctl disable --now eusam-rq-email-worker`, remove the file, `sudo systemctl daemon-reload`.
