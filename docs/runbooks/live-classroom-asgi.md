# Live classroom ASGI service (owner-run deploy block text)

Do not run until the owner decides. Needs the three packages signed off in
`docs/decisions/DEPENDENCIES.md`. Reviewed by chat-3 before use. ADR: `ADR-P21-002`.

Paths below follow `deploy/systemd/eusam-rq-worker.service`. OWNER: check them with
`systemctl cat eusam-backend` and edit `eusam-asgi.service` if they differ.

## What changes
- New: `eusam-asgi.service` (daphne, 127.0.0.1:8003), nginx snippet, one nginx `map`.
- Not changed: `eusam-backend` (8002), the database, existing nginx locations.
- Flag `LIVE_REALTIME_ENABLED` stays off until step 7.

## Step 1. Packages (after sign-off)
OWNER: check how the live `.venv` is built (uv sync or pip), then install the three pinned
packages the same way. Check: `.venv/bin/daphne --version` prints a version.

## Step 2. Back up nginx (block stops if it fails)
```
if sudo cp -a /etc/nginx/sites-available/eusam /home/ubuntu/eusam-nginx-before-ws.bak; then echo OK_BACKUP; else echo STOP_BACKUP_FAILED; fi
```
OWNER: check the real site file name in `/etc/nginx/sites-enabled/`.

## Step 3. Install the unit (not enabled yet)
```
if sudo cp /home/ubuntu/.openclaw/workspace-architect/E-USAM/deploy/systemd/eusam-asgi.service /etc/systemd/system/eusam-asgi.service; then sudo systemctl daemon-reload; echo OK_UNIT; else echo STOP_UNIT_FAILED; fi
```

## Step 4. Start it with the flag still off
```
if sudo systemctl start eusam-asgi; then sudo systemctl status eusam-asgi --no-pager; else echo STOP_START_FAILED; fi
```
You should see `active (running)`. With the flag off, `/ws/` is not routed: a socket gets 404.

## Step 5. nginx snippet
Copy `deploy/nginx-eusam-ws.conf` to `/etc/nginx/snippets/eusam-ws.conf` (location block only,
drop the comment lines about the map). Put the `map` line in a file in `/etc/nginx/conf.d/`.
Add `include /etc/nginx/snippets/eusam-ws.conf;` inside the `edu.usamif.com` 443 server block.
```
if sudo nginx -t; then sudo systemctl reload nginx; echo OK_NGINX; else echo STOP_NGINX_TEST_FAILED_RESTORE_BACKUP; fi
```

## Step 6. Enable at boot
`sudo systemctl enable eusam-asgi`

## Step 7. Turn the flag on (separate day, after staging memory check)
Set `LIVE_REALTIME_ENABLED=1` in the backend env file, then `sudo systemctl restart eusam-asgi`.
(`eusam-backend` does not need the flag: WSGI never routes sockets.)
Check: signed-in browser console, open a socket to `wss://edu.usamif.com/ws/live/ping/`,
send `ping`, receive `pong`. Logs: `sudo journalctl -u eusam-asgi -n 50`.
Watch memory: `systemctl show eusam-asgi -p MemoryCurrent`.

## Undo
1. Unset `LIVE_REALTIME_ENABLED`.
2. `sudo systemctl disable --now eusam-asgi`; remove `/etc/systemd/system/eusam-asgi.service`; `sudo systemctl daemon-reload`.
3. Remove the `include` line, or copy the backup back to the site file; `sudo nginx -t`; `sudo systemctl reload nginx`.

## Memory test (local, no live load)
`python manage.py test api.decks.tests_realtime` opens 200 fake consumers in one process and
prints `MEMORY N=200 ...`. Skips with a message if `channels` is not installed.
