"""P14 S2 T01: run learner SQL in a child process, never in the web process.

``run_queries(schema_sql, queries)`` starts ``practice_sql_child.py`` with a fresh
interpreter (``-I -S``), an empty temp dir as working directory, a bare
environment, its own session, and these limits: memory (RLIMIT_AS), CPU
(RLIMIT_CPU), no file writes, 16 open files, no network (best effort), and a hard
wall-clock timeout after which the parent kills the child. This module does not
import sqlite3.

Design choice: the web request waits for the child with the hard timeout (at most
``WALL_S`` seconds) instead of queueing to rq and polling. The child is a
separate OS process, so a runaway query can kill only itself. No new service, no
new dependency, nothing for the owner to start.

shortcut: one child per grading call, so a request holds a web worker for up to
WALL_S. The throttle ``practice_v2`` (60/min per user) bounds the load. Move to an
rq queue or a small service if SQL practice gets heavy use. The ceiling on
network isolation is the child's own block plus an optional user namespace; a
host-level jail (systemd IPAddressDeny or nsjail) would be stronger and is an
owner step, see the build report.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile

CHILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "practice_sql_child.py")
MEM_MB = 256
CPU_S = 4
WALL_S = 6
MAX_OUT_BYTES = 2_000_000


class RunnerFault(Exception):
    """The child gave no usable answer. ``kind``: timeout, too_big or error."""

    def __init__(self, kind="error"):
        super().__init__(kind)
        self.kind = kind


def _death_kind(proc, timed_out):
    if timed_out:
        return "timeout"
    if proc is None:
        return "error"
    if proc.returncode == 3:
        return "too_big"
    if proc.returncode == -signal.SIGXCPU:
        return "timeout"
    return "error"


def run_queries(schema_sql, queries, mem_mb=None, cpu_s=None, wall_s=None):
    """``(schema_ok, results)``. One result per query: ``(cols, rows)`` or ``RunnerFault``.

    ``rows`` is None when there are more than 200. Raises RunnerFault when the child
    died before it built the schema. ``mem_mb``, ``cpu_s`` and ``wall_s`` are for tests.
    """
    payload = json.dumps({"schema_sql": schema_sql, "queries": list(queries)})
    args = [sys.executable, "-I", "-S", CHILD, str(mem_mb or MEM_MB), str(cpu_s or CPU_S)]
    proc, timed_out = None, False
    with tempfile.TemporaryDirectory(prefix="practice-sql-") as tmp:
        try:
            proc = subprocess.run(
                args, input=payload.encode(), capture_output=True, timeout=wall_s or WALL_S, cwd=tmp,
                env={"LANG": "C.UTF-8", "PATH": "/usr/bin:/bin"}, start_new_session=True, check=False,
            )
            out = proc.stdout
        except subprocess.TimeoutExpired as exc:  # run() has already killed the child
            timed_out, out = True, exc.stdout or b""
        except OSError:
            raise RunnerFault("error") from None
    kind = _death_kind(proc, timed_out)
    lines = []
    for raw in out[:MAX_OUT_BYTES].splitlines():
        try:
            lines.append(json.loads(raw))
        except ValueError:
            break
    if not lines or not isinstance(lines[0], dict) or "schema" not in lines[0]:
        raise RunnerFault(kind)
    if lines[0]["schema"] != "ok":
        return False, []
    results = []
    for line in lines[1:1 + len(queries)]:
        if isinstance(line, dict) and line.get("kind") == "ok":
            rows = line.get("rows")
            results.append((line["cols"], None if rows is None else [tuple(tuple(v) for v in r) for r in rows]))
        else:
            k = line.get("kind") if isinstance(line, dict) else None
            results.append(RunnerFault(k if k in ("timeout", "too_big") else "error"))
    while len(results) < len(queries):  # the child died during this query
        results.append(RunnerFault(kind if kind != "error" else "too_big"))
    return True, results
