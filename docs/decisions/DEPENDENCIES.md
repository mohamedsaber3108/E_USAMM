# Dependencies log

Rule: before adding a dependency, record name, version, licence, why and alternatives here.
Pick the newest version published more than 7 days ago, outside any advisory range.

## P27 open source and learning science (ADR-P27-001)

Nothing is installed by P27-01. Versions are TODO: the Lead reads the package index (newest older than 7 days,
outside advisories, `pip-audit`, `npm audit --omit=dev`). Licences marked TODO are read from package metadata in the adding PR.
Full list with rejected options: `THIRD_PARTY_LICENSES.md`.

| Package | Version | Published | Licence | Why | Alternative |
|---|---|---|---|---|---|
| fsrs (py-fsrs), no `[optimizer]` extra, P27-02 (J02) | 6.3.4 (pinned `==` in `backend/pyproject.toml`) | approved by chat-3; 7-day check by the Lead (no network here) | MIT (read from wheel metadata); requires only typing-extensions | FSRS scheduler, server owns due dates | own SM-2 |
| imapclient, C5a-dep | 4.3.0 (pinned `==` in `backend/pyproject.toml`) | 2026-11-17 (read on PyPI by the Lead) | BSD-3-Clause (not re-read) | read the staff mailbox over IMAP (C5a) | stdlib imaplib |
| email-reply-parser, C5a | 0.5.12 (pinned `==`) | 2020-10-07 (read on PyPI by the Lead) | MIT (not re-read) | strip quoted text from replies (C5a) | own regex |
| h5p-standalone, P27-08b | TODO | not checked | MIT player (content has own licences) | play H5P in a sandboxed iframe | full H5P server |
| inkjs (runtime only), P27-09 | TODO | not checked | MIT (TODO verify) | run ink stories | none |
| vitest-axe (dev), P27-07a | not used | n/a | MIT (TODO verify) | rejected by chat-3 12-15: use axe-core directly | axe-core 4.14.1 |
| axe-core 4.14.1, MPL-2.0, devDependency, tests only, not shipped (J07a, P27-07a) | 4.14.1 | chat-3 approved 12-15 (date not read here) | MPL-2.0 | axe checks in unit tests through own helper `frontend/src/test/axe.ts` | vitest-axe (rejected) |
| ts-fsrs | not used | n/a | MIT (TODO verify) | rejected: client can be changed by the learner | server due dates |
| pyBKT | not used in web image | n/a | MIT (TODO verify) | rejected: numpy, scipy, pandas, compiled extension; offline golden numbers only | own pure-Python BKT |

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
