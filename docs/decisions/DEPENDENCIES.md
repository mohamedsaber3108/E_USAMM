# Dependencies log

Rule: before adding a dependency, record name, version, licence, why and alternatives here.
Pick the newest version published more than 7 days ago, outside any advisory range.

## Pending owner sign-off: live classroom (ADR-P21-002, RQ-064)

| Package | Version | Published | Licence | Why | Alternative |
|---|---|---|---|---|---|
| channels | OWNER: pick | not checked | BSD-3-Clause (per P21 spec, not re-checked) | websocket consumers | SSE only, polling |
| channels-redis | OWNER: pick | not checked | BSD-3-Clause (per P21 spec, not re-checked) | channel layer on the existing Redis | in-memory layer (one process only) |
| daphne | OWNER: pick | not checked | BSD-3-Clause (per P21 spec, not re-checked) | ASGI server | uvicorn |

The worker had no network, so versions and publish dates were not read from the package
index. Before adding: read the dates on PyPI, choose the newest release older than 7 days,
check `pip-audit`, pin with `==` in `backend/pyproject.toml`, refresh `backend/uv.lock`.
`channels-redis` pins a `redis` range: check it fits `redis>=6.4.0`.
