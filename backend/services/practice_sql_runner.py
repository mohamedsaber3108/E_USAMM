"""P14 S2 T01: run learner SQL in a child process, never in the web process.

``run_queries(schema_sql, queries)`` starts ``practice_sql_child.py`` with a fresh
interpreter (``-I -S``), an empty temp dir as working directory, a bare
environment (LANG and PATH only: this host's venv python needs no LD_LIBRARY_PATH),
and its own session and process group. The child sets its own limits: memory
(RLIMIT_AS, RLIMIT_DATA), stack, CPU, no new processes (RLIMIT_NPROC), no file
writes, 16 open files, no network (best effort). After ``WALL_S`` seconds the parent
kills the whole process group with SIGKILL. This module does not import sqlite3.

At most ``PRACTICE_SQL_MAX_CONCURRENT`` children (default 4) run at the same time on
the host, counted across all web workers with advisory file locks in the temp dir
(a lock goes away when its holder dies). A request that finds no free slot gets
``RunnerBusy`` at once, so web workers are not held waiting.

Design choice: the web request waits for the child with the hard timeout (at most
``WALL_S`` seconds) instead of queueing to rq and polling. The child is a
separate OS process, so a runaway query can kill only itself. No new service, no
new dependency, nothing for the owner to start.

shortcut: one child per grading call, so a request holds a web worker for up to
WALL_S (the cap above bounds how many). The throttle ``practice_v2`` (60/min per
user) also bounds the load. Move to an rq queue or a small service if SQL practice
gets heavy use. RLIMIT_NPROC is not enforced for root; run the web service as an
unprivileged user. Network isolation is the child's own socket block plus an
optional user namespace; a host-level jail (nsjail, bubblewrap) would be stronger
and is an owner step, see the build report.
"""

from __future__ import annotations

import fcntl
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
DEFAULT_MAX_CONCURRENT = 4


class RunnerFault(Exception):
    """The child gave no usable answer. ``kind``: timeout, too_big, error or busy."""

    def __init__(self, kind="error"):
        super().__init__(kind)
        self.kind = kind


class RunnerBusy(RunnerFault):
    """All slots are in use. Nothing ran; the caller says "busy, try again"."""

    def __init__(self):
        super().__init__("busy")


def _max_concurrent():
    try:
        from django.conf import settings

        n = int(getattr(settings, "PRACTICE_SQL_MAX_CONCURRENT", DEFAULT_MAX_CONCURRENT))
    except Exception:  # noqa: BLE001 - settings not configured or a bad value: use the default
        n = DEFAULT_MAX_CONCURRENT
    return max(1, n)


def _acquire_slot():
    """File descriptor holding one of the slot locks. Raises RunnerBusy when all are taken."""
    for i in range(_max_concurrent()):
        try:
            fd = os.open(os.path.join(tempfile.gettempdir(), "eusam-practice-sql-%d.lock" % i), os.O_CREAT | os.O_RDWR, 0o600)
        except OSError:
            raise RunnerFault("error") from None
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except OSError:
            os.close(fd)
    raise RunnerBusy()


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


def _spawn(payload, mem_mb, cpu_s, wall_s):
    """(process, stdout bytes, timed_out). On a time-out the whole process group is killed."""
    args = [sys.executable, "-I", "-S", CHILD, str(mem_mb), str(cpu_s)]
    with tempfile.TemporaryDirectory(prefix="practice-sql-") as tmp:
        try:
            proc = subprocess.Popen(
                args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=tmp,
                env={"LANG": "C.UTF-8", "PATH": "/usr/bin:/bin"}, start_new_session=True,
            )
        except OSError:
            raise RunnerFault("error") from None
        try:
            out, _ = proc.communicate(payload, timeout=wall_s)
            return proc, out, False
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)  # the child and anything it started
            except OSError:
                proc.kill()
            out, _ = proc.communicate()
            return proc, out, True
        except BaseException:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                proc.kill()
            proc.wait()
            raise


def run_queries(schema_sql, queries, mem_mb=None, cpu_s=None, wall_s=None):
    """``(schema_ok, results)``. One result per query: ``(cols, rows)`` or ``RunnerFault``.

    ``rows`` is None when there are more than 200. Raises RunnerBusy when no slot is
    free, and RunnerFault when the child could not start or died before it built the
    schema. ``mem_mb``, ``cpu_s`` and ``wall_s`` are for tests.
    """
    # UTF-8, not ASCII escapes: an Arabic schema stays about 2 bytes a letter, not 6.
    payload = json.dumps({"schema_sql": schema_sql, "queries": list(queries)}, ensure_ascii=False).encode("utf-8", "replace")
    fd = _acquire_slot()
    try:
        proc, out, timed_out = _spawn(payload, mem_mb or MEM_MB, cpu_s or CPU_S, wall_s or WALL_S)
    finally:
        os.close(fd)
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
