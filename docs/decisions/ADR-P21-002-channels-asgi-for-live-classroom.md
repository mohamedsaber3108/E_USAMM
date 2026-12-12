# ADR-P21-002: Django Channels on a separate ASGI service for the live classroom

Status: proposed (RQ-064, P21-A5-T1 and T2). Date: 2026-12-10. Owner default O13.

## Context
Live decks need the room to move together: the presenter changes a card and every
phone follows, and answers flow back. The live app is WSGI (gunicorn on 8002). WSGI
cannot hold many open sockets cheaply. Redis already runs (cache and django-rq).
`backend/config/asgi.py` existed but had only plain HTTP.

## Options
| Option | Good | Bad |
|---|---|---|
| A. Django Channels + `channels-redis` + `daphne`, own service | Two-way, one stack, uses current Redis, standard Django path | 3 new packages, 1 new service, nginx upgrade rules |
| B. SSE only (server pushes, phone posts answers by HTTP) | No new package for push, simple proxy | Needs WSGI workers held open per viewer, no cheap two-way, hard to scale on gunicorn sync workers |
| C. Poll every 2 s | Nothing new | Load grows with room size, slow feel |
| D. Hosted realtime (Pusher, Ably) | Nothing to run | New spend and new vendor, owner decision |

## Decision
Option A. A is the spec choice (P21 A5) and the owner default. Option C stays as the
fallback in the audience view (RQ-065). D is rejected: new spend.

- New unit `eusam-asgi.service` runs `daphne` on `127.0.0.1:8003`. `eusam-backend`
  (gunicorn, 8002) is not changed. The unit is not enabled by default.
- nginx gets a separate snippet `deploy/nginx-eusam-ws.conf` with `location /ws/`.
  The live config is not edited by the repo.
- Channel layer: the existing Redis, database number 2 (`CHANNEL_REDIS_URL` can change it).
  No new service.
- Flag `LIVE_REALTIME_ENABLED`, off by default (settings value, else env var). With
  the flag off, `config/asgi.py` returns the plain Django app and no websocket route
  exists. With the flag on but `channels` missing, it logs an error and mounts nothing.
- Sockets need a signed-in session (`AuthMiddlewareStack`) and an allowed Origin
  (`AllowedHostsOriginValidator`). Anonymous guests are decided in RQ-065.
- Only a ping consumer ships here. Live session state is RQ-065.

## Dependencies (owner sign-off needed, not added by this PR)
`channels`, `channels-redis` (both BSD-3-Clause) and `daphne` (BSD-3-Clause). Licences
are the upstream licences as listed in the P21 spec; they were NOT re-checked from the
package index in this PR (no network). Versions and publish dates: see
`docs/decisions/DEPENDENCIES.md`. They are not in `pyproject.toml` or `uv.lock` yet.
The code imports them only behind the flag, with an import guard.

## Memory
`api/decks/tests_realtime.py` opens 200 fake consumers in one process (in-memory
layer) and prints bytes per connection. It is a floor, not a live number: real
sockets also cost daphne and kernel buffers. The unit caps the service at
`MemoryHigh=512M`, `MemoryMax=768M`. Measure again on staging before turning the flag on.

## Rollback
1. Unset `LIVE_REALTIME_ENABLED`.
2. `sudo systemctl disable --now eusam-asgi`, remove the unit, `daemon-reload`.
3. Remove the `include` line from the nginx server block, `nginx -t`, reload.
Nothing in the database changes. WSGI is untouched throughout.

## Consequences
One more process to watch. WebSocket rooms are lost on service restart; clients must
reconnect and resync from server state (RQ-065). CSP `connect-src 'self'` covers
same-origin `wss:` in current browsers; add `wss://edu.usamif.com` if an older Safari matters.
