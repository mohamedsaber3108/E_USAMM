"""P14 S2 T01: the child process that runs learner SQL. Stdlib only.

The web process never imports this module and never imports sqlite3 for
learner queries. ``services.practice_sql_runner`` starts it as a script::

    python -I -S practice_sql_child.py MEM_MB CPU_S   (JSON on stdin, JSON lines on stdout)

stdin: ``{"schema_sql": text, "queries": [text, ...]}``.
stdout, one JSON line each: first ``{"schema": "ok" | "error"}``, then one line per
query: ``{"kind": "ok", "cols": n, "rows": [[["n", 1.0], ...], ...] | null}`` or
``{"kind": "error" | "timeout" | "too_big"}``. A line is written before the next
query starts, so a kill still leaves the earlier answers.

Limits set here, before any learner text is read: RLIMIT_AS and RLIMIT_DATA (memory),
RLIMIT_STACK, RLIMIT_CPU, RLIMIT_NPROC 0 (no new process or thread), RLIMIT_FSIZE 0,
RLIMIT_NOFILE, RLIMIT_CORE 0. stdin is UTF-8 JSON, at most MAX_STDIN_BYTES. The working directory is an empty
temp dir made by the parent. The ``socket`` module is blocked, and a new empty
network namespace is tried (best effort; it needs unprivileged user namespaces).

The SQL rules are the RQ-135 rules, unchanged: read-only authorizer with a
function allowlist, step budget, wall clock, page cap, size caps.
"""

import json
import math
import re
import sqlite3
import sys
import time

MAX_SQL_CHARS = 1000
MAX_SCHEMA_CHARS = 20000
MAX_ROWS = 200
MAX_COLUMNS = 20
MAX_RESULT_BYTES = 200_000
TIME_LIMIT_S = 1.0
STEP_EVERY = 1000  # VM instructions between progress checks
MAX_STEPS = 400  # checks allowed: about 400k instructions per query
PAGE_CAP = 2000  # pages (about 8 MB) for the main and temp databases
FETCH_CHUNK = 20
STACK_BYTES = 8 * 1024 * 1024
MAX_STDIN_BYTES = 200_000  # 20000 schema chars at up to 4 UTF-8 bytes, plus the queries

# Everything else is denied, including zeroblob, randomblob, printf, random and fts3_tokenizer.
ALLOWED_FUNCS = frozenset({
    "abs", "avg", "cast", "ceil", "ceiling", "coalesce", "count", "date", "datetime", "dense_rank", "first_value",
    "floor", "glob", "group_concat", "hex", "ifnull", "iif", "instr", "julianday", "lag", "last_value", "lead",
    "length", "like", "lower", "ltrim", "max", "min", "nullif", "ntile", "rank", "replace", "round", "row_number",
    "rtrim", "sign", "strftime", "substr", "substring", "sum", "time", "total", "trim", "typeof", "upper",
})
_START_RE = re.compile(r"^\s*(select|with)\b", re.IGNORECASE)


class SchemaError(Exception):
    """The author's schema did not build."""


class SqlFault(Exception):
    """The query did not run. ``kind``: error, timeout or too_big."""

    def __init__(self, kind="error"):
        super().__init__(kind)
        self.kind = kind


def _authorizer(action, arg1, arg2, dbname, source):
    if action == sqlite3.SQLITE_READ:
        return sqlite3.SQLITE_DENY if str(arg1).lower().startswith("sqlite_") else sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION:
        return sqlite3.SQLITE_OK if str(arg2).lower() in ALLOWED_FUNCS else sqlite3.SQLITE_DENY
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def connect(schema_sql):
    """In-memory database from the author's schema. Raises SchemaError if it fails."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(schema_sql)
        conn.execute("PRAGMA temp_store = MEMORY")
        conn.execute("PRAGMA max_page_count = %d" % PAGE_CAP)
        conn.execute("PRAGMA temp.max_page_count = %d" % PAGE_CAP)
        conn.execute("PRAGMA query_only = ON")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100_000)
        conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_SQL_CHARS * 2)
        conn.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 40)
        conn.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 8)
        conn.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, MAX_COLUMNS)
        conn.setlimit(sqlite3.SQLITE_LIMIT_FUNCTION_ARG, 8)
        conn.set_authorizer(_authorizer)
    except (sqlite3.Error, OverflowError):
        conn.close()
        raise SchemaError() from None
    return conn


def _norm(v):
    if isinstance(v, bool) or isinstance(v, (int, float)):
        f = float(v)
        return ("n", round(f, 9)) if math.isfinite(f) else ("s", str(f))
    if v is None:
        return ("z", "")
    if isinstance(v, bytes):
        return ("b", v.hex())
    return ("s", str(v))


def _size(v) -> int:
    return len(v) if isinstance(v, (str, bytes)) else 8


def run(conn, sql):
    """(column count, rows). Raises SqlFault. ``rows`` is None when there are more than MAX_ROWS."""
    if not _START_RE.match(sql):
        raise SqlFault("error")
    steps = [0]
    deadline = time.monotonic() + TIME_LIMIT_S
    why = []

    def budget():
        steps[0] += 1
        if steps[0] > MAX_STEPS or time.monotonic() > deadline:
            why.append("timeout")
            return 1
        return 0

    conn.set_progress_handler(budget, STEP_EVERY)
    try:
        cur = conn.execute(sql)
        cols = len(cur.description or ())
        got, total = [], 0
        while len(got) <= MAX_ROWS:
            chunk = cur.fetchmany(FETCH_CHUNK)
            if not chunk:
                break
            for row in chunk:
                total += sum(_size(v) for v in row) + 8
            if total > MAX_RESULT_BYTES:
                raise SqlFault("too_big")
            got.extend(chunk)
    except (sqlite3.Error, sqlite3.Warning, OverflowError, ValueError, RecursionError):
        raise SqlFault("timeout" if why else "error") from None
    finally:
        conn.set_progress_handler(None, 0)
    if len(got) > MAX_ROWS:
        return cols, None
    return cols, [tuple(_norm(v) for v in row) for row in got]


def _limits(mem_mb, cpu_s):
    import resource

    mem = int(mem_mb) * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (mem, mem))  # all address space
    resource.setrlimit(resource.RLIMIT_DATA, (mem, mem))  # heap and private writable maps
    resource.setrlimit(resource.RLIMIT_STACK, (STACK_BYTES, STACK_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (int(cpu_s), int(cpu_s) + 1))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))
    resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))  # no fork, no threads (not enforced for root)


def _no_network():
    sys.modules["socket"] = None  # any later import of socket fails
    try:  # best effort: a new, empty network namespace (user + net)
        import ctypes

        ctypes.CDLL(None, use_errno=True).unshare(0x10000000 | 0x40000000)
    except Exception:  # noqa: BLE001 - not available here; the socket block and the authorizer remain
        pass


def _emit(obj):
    sys.stdout.write(json.dumps(obj, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def main(argv):
    _limits(argv[1], argv[2])
    _no_network()
    try:
        raw = sys.stdin.buffer.read(MAX_STDIN_BYTES + 1)
        if len(raw) > MAX_STDIN_BYTES:
            raise ValueError
        payload = json.loads(raw.decode("utf-8"))
        schema, queries = payload["schema_sql"], payload["queries"]
        if not isinstance(schema, str) or len(schema) > MAX_SCHEMA_CHARS or not isinstance(queries, list):
            raise ValueError
        # A long query is not refused here: SQLite's own length limit (2 x MAX_SQL_CHARS) answers it with an error.
        if not all(isinstance(q, str) for q in queries):
            raise ValueError
    except (ValueError, KeyError, TypeError):
        return 2
    try:
        conn = connect(schema)
    except SchemaError:
        _emit({"schema": "error"})
        return 0
    except MemoryError:
        return 3
    _emit({"schema": "ok"})
    for q in queries:
        try:
            cols, rows = run(conn, q)
            _emit({"kind": "ok", "cols": cols, "rows": None if rows is None else [list(r) for r in rows]})
        except SqlFault as fault:
            _emit({"kind": fault.kind})
        except MemoryError:
            return 3  # the parent reads a missing line as too_big
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
