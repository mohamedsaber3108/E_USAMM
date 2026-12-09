# ADR-T4: Valkey evaluation (note)

Status: note, no change now. Source: `docs/kiro-pack/next/01_ADR_EDUCATION_OS_INTO_USAM.md` ("Valkey instead of Redis: accept as an infra option, choose when upgrading Redis").

## Facts read from main
- `docker-compose.yml` runs `redis:7-alpine` with a healthcheck `redis-cli ping`.
- `REDIS_URL=redis://redis:6379/0` is used by the backend and the rq worker.
- `deploy/systemd/*.service` wait for `redis.service` on the host.
- `backend/pyproject.toml` has `redis>=6.4.0` (client) and `django-rq>=3.1`.

## Decision
Do not switch now. Re-decide at the next Redis upgrade (any move past Redis 7).

## Why it is a low-risk option
- Valkey is a fork of Redis 7.2 with the same wire protocol. The Python `redis` client and `django-rq` should work unchanged.
- The change would be the image name in compose and the package name on the host. `REDIS_URL` stays the same.
- This is an engineering judgment. It is not yet tested here.

## Check before switching (all open)
1. Licence terms of the Redis version we would upgrade to, and of the Valkey version (verify from the project pages at that time; not checked offline).
2. Run the rq worker and the email worker against Valkey on staging for one release.
3. Confirm persistence files (RDB/AOF) load in Valkey, or start empty (rq queues only hold short jobs).
4. Record the choice, version and licence in `docs/decisions/DEPENDENCIES.md` if that file exists by then.

## Rollback
Put the old image or package back and restart the workers. No data format change is made by this note.
