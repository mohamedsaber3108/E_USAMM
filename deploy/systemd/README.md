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
