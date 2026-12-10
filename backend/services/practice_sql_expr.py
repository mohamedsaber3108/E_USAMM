"""P14 S2 T02 and T03: graders for ``sql_query`` and ``expression`` (ADR-P14-003).

No LLM, no network, no new dependency. Same return shape as practice_graders:
``{correct, score, per_part, feedback_key}``. The key is never returned.

``sql_query``: the learner types one SELECT. The server builds a throwaway
in-memory SQLite database from the author's ``schema_sql``, runs the learner's
query and the author's ``expected_sql`` on it, and compares the result sets
(column count and rows, not column names). The learner query runs under a
read-only authorizer (SELECT and reads only; no PRAGMA, ATTACH, writes or
sqlite_* tables), a step budget, size limits, and a row cap.

``expression``: the learner types an algebra expression. It is right when it
gives the same number as the author's reference at several fixed sample points,
using the same whitelist evaluator as the generator (no eval, no sympy).

shortcut: ``sql_query`` runs in the web process on an in-memory database. The
authorizer and step budget bound it, but real isolation is the code runner
(P14-S2-T01); move it there when that lands. ``expression`` compares at 8 sample
points, so it is numeric equality, not symbolic proof: two expressions that agree
at all 8 points but differ elsewhere pass. SymPy (ADR-P14-002) needs its own
review and is not added here.
"""

from __future__ import annotations

import math
import re
import sqlite3

from services.practice_generator import ExpressionError, evaluate_expression
from services.practice_graders import GraderSpecError, _bad, _result

MAX_SQL_CHARS = 1000
MAX_SCHEMA_CHARS = 20000
MAX_ROWS = 200
STEP_EVERY = 1000  # VM instructions between progress checks
MAX_STEPS = 400  # checks allowed: about 400k instructions per query
MAX_EXPR_CHARS = 300

_DENIED_FUNCS = {"load_extension", "readfile", "writefile"}
_START_RE = re.compile(r"^\s*(select|with)\b", re.IGNORECASE)


# ---------------------------------------------------------------- sql_query


class _SqlFault(Exception):
    """The query did not run (error, not allowed, or too slow)."""


def _authorizer(action, arg1, arg2, dbname, source):
    if action == sqlite3.SQLITE_READ:
        return sqlite3.SQLITE_DENY if str(arg1).lower().startswith("sqlite_") else sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION:
        return sqlite3.SQLITE_DENY if str(arg2).lower() in _DENIED_FUNCS else sqlite3.SQLITE_OK
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def _connect(schema_sql):
    """In-memory database from the author's schema. Raises GraderSpecError if it fails."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(schema_sql)
        conn.execute("PRAGMA query_only = ON")
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100_000)
        conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, MAX_SQL_CHARS * 2)
        conn.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 40)
        conn.setlimit(sqlite3.SQLITE_LIMIT_COMPOUND_SELECT, 8)
        conn.set_authorizer(_authorizer)
    except (sqlite3.Error, OverflowError):
        conn.close()
        raise GraderSpecError("schema_sql does not build") from None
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


def _run(conn, sql):
    """(column count, rows). Raises _SqlFault. Rows beyond MAX_ROWS give None rows."""
    if not _START_RE.match(sql):
        raise _SqlFault("not a select")
    steps = [0]

    def budget():
        steps[0] += 1
        return 1 if steps[0] > MAX_STEPS else 0

    conn.set_progress_handler(budget, STEP_EVERY)
    try:
        cur = conn.execute(sql)
        got = cur.fetchmany(MAX_ROWS + 1)
        cols = len(cur.description or ())
    except (sqlite3.Error, sqlite3.Warning, OverflowError, ValueError, RecursionError):
        raise _SqlFault("query failed") from None
    finally:
        conn.set_progress_handler(None, 0)
    if len(got) > MAX_ROWS:
        return cols, None
    return cols, [tuple(_norm(v) for v in row) for row in got]


def reference_result(spec):
    """(columns, rows) of the author's query. Raises GraderSpecError on a bad spec."""
    if not isinstance(spec, dict):
        raise GraderSpecError("spec must be an object")
    schema, expected = spec.get("schema_sql"), spec.get("expected_sql")
    if not isinstance(schema, str) or not schema.strip() or len(schema) > MAX_SCHEMA_CHARS:
        raise GraderSpecError("schema_sql must be short non-empty text")
    if not isinstance(expected, str) or not expected.strip() or len(expected) > MAX_SQL_CHARS:
        raise GraderSpecError("expected_sql must be short non-empty text")
    if not isinstance(spec.get("ordered", False), bool):
        raise GraderSpecError("ordered must be true or false")
    conn = _connect(schema)
    try:
        try:
            cols, rows = _run(conn, expected)
        except _SqlFault:
            raise GraderSpecError("expected_sql does not run") from None
    finally:
        conn.close()
    if rows is None:
        raise GraderSpecError("expected_sql gives too many rows")
    return cols, rows


def sql_rows(spec, sql):
    """(columns, rows) of any query on the template database, or None if it fails. For the validator."""
    conn = _connect(spec["schema_sql"])
    try:
        return _run(conn, sql)
    except _SqlFault:
        return None
    finally:
        conn.close()


def same_result(spec, a, b) -> bool:
    if a[0] != b[0] or b[1] is None:
        return False
    if spec.get("ordered", False):
        return a[1] == b[1]
    return sorted(a[1], key=repr) == sorted(b[1], key=repr)


def grade_sql_query(spec, submission) -> dict:
    """``submission``: ``{"sql": text}``. A query that errors gets ``sql_error``, not a 400."""
    want = reference_result(spec)
    if not isinstance(submission, dict):
        return _bad()
    text = submission.get("sql")
    if not isinstance(text, str):
        return _bad()
    if len(text) > MAX_SQL_CHARS:
        return _bad("too_large")
    if not text.strip():
        return _bad("empty")
    conn = _connect(spec["schema_sql"])
    try:
        try:
            got = _run(conn, text.strip().rstrip(";"))
        except _SqlFault:
            return _result(False, 0, {}, "sql_error")
    finally:
        conn.close()
    ok = same_result(spec, want, got)
    return _result(ok, 100 if ok else 0, {"sql": ok}, "correct" if ok else "incorrect")


# ---------------------------------------------------------------- expression

_SAMPLES = (2, 3, -1.5, 0.5, 7, -4, 1.25, 5)
_VAR_RE = re.compile(r"^[a-z]$")
_MIN_POINTS = 4
_DIGITS = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
_SYMBOLS = {ord("×"): "*", ord("÷"): "/", ord("−"): "-", ord("٫"): "."}


def _variables(spec, params):
    names = spec.get("variables")
    if not isinstance(names, list) or not 1 <= len(names) <= 3:
        raise GraderSpecError("variables must be a list of 1 to 3 letters")
    for n in names:
        if not isinstance(n, str) or not _VAR_RE.match(n) or n in params:
            raise GraderSpecError("variables must be single letters that are not params")
    if len(set(names)) != len(names):
        raise GraderSpecError("variables hold a duplicate")
    return names


def _points(names, params):
    for k in range(len(_SAMPLES)):
        env = dict(params)
        for i, n in enumerate(names):
            env[n] = _SAMPLES[(k + 3 * i) % len(_SAMPLES)]
        yield env


def _number(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def normalize_expression(text) -> str:
    """Typed text to the generator's expression syntax: ``^`` is power, Arabic digits and × ÷ − work."""
    return text.translate(_DIGITS).translate(_SYMBOLS).replace("^", "**")


def grade_expression(spec, params, submission) -> dict:
    """``spec``: ``{"expression": reference, "variables": ["x"], "tolerance": rel (default 1e-9)}``.

    ``submission``: ``{"expression": text}``. The reference may use the item's params.
    A text that cannot be read gets ``bad_expression`` (a normal result, not a 400).
    """
    if not isinstance(spec, dict) or not isinstance(params, dict):
        raise GraderSpecError("spec and params must be objects")
    names = _variables(spec, params)
    tol = spec.get("tolerance", 1e-9)
    if isinstance(tol, bool) or not isinstance(tol, (int, float)) or not 0 <= tol <= 0.01:
        raise GraderSpecError("tolerance must be a number from 0 to 0.01")
    ref = []
    for env in _points(names, params):
        try:
            v = _number(evaluate_expression(spec.get("expression"), env))
        except ExpressionError:
            continue  # the reference is undefined here (for example divide by zero)
        if v is not None:
            ref.append((env, v))
    if len(ref) < _MIN_POINTS:
        raise GraderSpecError("reference expression gives a number at too few sample points")

    if not isinstance(submission, dict):
        return _bad()
    raw = submission.get("expression")
    if not isinstance(raw, str):
        return _bad()
    if len(raw) > MAX_EXPR_CHARS:
        return _bad("too_large")
    if not raw.strip():
        return _bad("empty")
    text = normalize_expression(raw)
    ok = True
    for env, want in ref:
        try:
            got = _number(evaluate_expression(text, env))
        except ExpressionError:
            return _result(False, 0, {}, "bad_expression")
        if got is None or not math.isclose(got, want, rel_tol=tol, abs_tol=1e-9):
            ok = False
    return _result(ok, 100 if ok else 0, {"expression": ok}, "correct" if ok else "incorrect")
