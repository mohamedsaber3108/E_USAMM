# ADR-P12-002: A live rq worker as a systemd unit

Status: proposed (docs only). Default taken, owner may change.

## Context
`django_rq` is installed in settings. `RQ_QUEUES["default"]` uses `REDIS_URL` (default `redis://127.0.0.1:6379/0`). Code enqueues jobs in `core/tasks.py`, `translation/engine.py`, `courses/signals.py`, `tasks/course_generation_tasks.py` and `tasks/notification_tasks.py`. The only worker in the repo is the compose `worker` service, which does not run in production. The Lead verified there is no worker unit on the host. So jobs queued by the live app have no consumer. `admin_ai/views_ops.py` `_check_rq` reports queue depth, failed jobs and worker count; it should show 0 workers.

The release 1 sheet (v5) lists this as REMAINING P1: it is needed before any job feature is turned on.

## Options
1. systemd unit on the host, same shape as `eusam-backend.service`.
2. Start the compose `worker` service only (needs the whole compose stack and its own Redis).
3. Run jobs inline (no queue).

## Decision
Option 1. File `deploy/systemd/eusam-rq-worker.service`:
- `User` and `Group` `ubuntu`, same `WorkingDirectory` as the backend unit, same `DJANGO_SETTINGS_MODULE`, `PATH` with the `.venv`.
- `ExecStart`: the venv python with `manage.py rqworker default` (the compose test `tests_ops_health_worker.py` already insists that the worker runs inside the uv venv).
- `After` and `Wants` for `redis.service` and `postgresql.service`.
- `Restart=always`, `RestartSec=3`.
- No secret in the file. The app reads its own env, as the backend unit does (how the backend gets its env file on the host is not known: owner to confirm the same method applies, O2).

`deploy.sh` and `rollback.sh` restart it after the backend, only if it is installed. Installing is an owner step.

Jobs that run for a long time (course generation) need a longer timeout than `RQ_DEFAULT_TIMEOUT` 300 s. Slice 1 does not change it. Run one worker process first; scale by a second unit instance only after the queue depth shows a need.

## Consequences
Once the worker runs, queued jobs that piled up in Redis start to run. Before the first start, read the queue depth in the admin health page and decide whether to empty it (some old jobs may be stale). Feature flags for job-based features stay off until a job runs end to end on the host. Memory: one more Python process on a host with low free memory (not measured).

## Rollback
`systemctl stop` and `disable` the unit. Queue stays in Redis. The backend is unaffected.
