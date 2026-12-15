"""P14 S2 T02 and T03: graders for ``sql_query`` and ``expression`` (ADR-P14-003).

No LLM, no network, no new dependency. Same return shape as practice_graders:
``{correct, score, per_part, feedback_key}``. The key is never returned.

``sql_query``: the learner types one SELECT. The server builds a throwaway
in-memory SQLite database from the author's ``schema_sql``, runs the learner's
query and the author's ``expected_sql`` on it, and compares the result sets
(column count and rows, not column names). The learner query runs under:

* a read-only authorizer: SELECT and reads only, no PRAGMA, ATTACH or writes,
  no ``sqlite_*`` tables, and only the functions in ``ALLOWED_FUNCS`` (so no
  zeroblob, randomblob, fts3_tokenizer, load_extension);
* a step budget and a wall-clock limit (``TIME_LIMIT_S``) in one progress handler;
* size limits: value length, SQL length, 20 columns, 200 rows, ``MAX_RESULT_BYTES``
  of result checked while rows are read, ``temp_store=MEMORY`` and a page cap.

Feedback says what is wrong in general terms (columns, row count, values, order,
time out, too big), never the expected values. When the spec has ``ordered: true``
the first differing row number is also given.

``expression``: the learner types an algebra expression. It is right when it
gives the same number as the author's reference at fixed sample points plus
random ones seeded by the item, using the same whitelist evaluator as the
generator (no eval, no sympy). Comparisons, ``and``/``or``/``not`` and strings
are refused for the learner text.

shortcut: ``sql_query`` runs in the web process on an in-memory database. Python's
sqlite3 has no hard heap limit, so memory is bounded by the limits above, not
capped. BEFORE PRACTICE_V2_ENABLED goes ON, move the SQL runner out of the web
process (code runner P14-S2-T01). ``expression`` is numeric equality at 8 fixed
and 6 random points, not a symbolic proof. SymPy (ADR-P14-002) needs its own
review and is not added here.
"""

from __future__ import annotations

import ast
import math
import random
import re
import sqlite3
import time

from services.practice_generator import ExpressionError, evaluate_expression
from services.practice_graders import GraderSpecError, _bad, _result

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
MAX_EXPR_CHARS = 300

# Everything else is denied, including zeroblob, randomblob, printf, random and fts3_tokenizer.
ALLOWED_FUNCS = frozenset({
    "abs", "avg", "cast", "ceil", "ceiling", "coalesce", "count", "date", "datetime", "dense_rank", "first_value",
    "floor", "glob", "group_concat", "hex", "ifnull", "iif", "instr", "julianday", "lag", "last_value", "lead",
    "length", "like", "lower", "ltrim", "max", "min", "nullif", "ntile", "rank", "replace", "round", "row_number",
    "rtrim", "sign", "strftime", "substr", "substring", "sum", "time", "total", "trim", "typeof", "upper",
})
_START_RE = re.compile(r"^\s*(select|with)\b", re.IGNORECASE)


# ---------------------------------------------------------------- sql_query


class _SqlFault(Exception):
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


def _connect(schema_sql):
    """In-memory database from the author's schema. Raises GraderSpecError if it fails."""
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


def _size(v) -> int:
    return len(v) if isinstance(v, (str, bytes)) else 8


def _run(conn, sql):
    """(column count, rows). Raises _SqlFault. ``rows`` is None when there are more than MAX_ROWS."""
    if not _START_RE.match(sql):
        raise _SqlFault("error")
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
                raise _SqlFault("too_big")
            got.extend(chunk)
    except (sqlite3.Error, sqlite3.Warning, OverflowError, ValueError, RecursionError):
        raise _SqlFault("timeout" if why else "error") from None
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
    for name in ("schema_text", "schema_text_ar"):
        if not isinstance(spec.get(name, ""), str) or len(spec.get(name, "")) > 2000:
            raise GraderSpecError("%s must be short text" % name)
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


def _why_wrong(spec, want, got):
    """(feedback_key, per_part) saying what is wrong, never the expected values."""
    per_part = {"sql": False}
    if got[0] != want[0]:
        return "sql_columns", per_part
    if got[1] is None or len(got[1]) > len(want[1]):
        return "sql_too_many_rows", per_part
    if len(got[1]) < len(want[1]):
        return "sql_too_few_rows", per_part
    if spec.get("ordered", False):
        for i, (a, b) in enumerate(zip(want[1], got[1]), start=1):
            if a != b:
                if sorted(want[1], key=repr) == sorted(got[1], key=repr):
                    return "sql_order", per_part
                per_part["first_diff_row"] = i
                return "sql_row", per_part
    return "sql_values", per_part


def grade_sql_query(spec, submission) -> dict:
    """``submission``: ``{"sql": text}``. A query that fails gets ``sql_error``, ``sql_timeout`` or ``sql_too_big``, not a 400."""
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
        except _SqlFault as fault:
            return _result(False, 0, {}, {"timeout": "sql_timeout", "too_big": "sql_too_big"}.get(fault.kind, "sql_error"))
    finally:
        conn.close()
    if same_result(spec, want, got):
        return _result(True, 100, {"sql": True}, "correct")
    key, per_part = _why_wrong(spec, want, got)
    return _result(False, 0, per_part, key)


# ---------------------------------------------------------------- expression

_SAMPLES = (2, 3, -1.5, 0.5, 7, -4, 1.25, 5)
RANDOM_POINTS = 6
_VAR_RE = re.compile(r"^[a-z]$")
_MIN_POINTS = 4
_DIGITS = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
_SYMBOLS = {ord("×"): "*", ord("÷"): "/", ord("−"): "-", ord("٫"): "."}
_CALLS = {"abs", "round", "min", "max"}
_NODES = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Constant, ast.Load,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd,
)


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


def _points(names, params, seed=None):
    """Fixed points, then RANDOM_POINTS seeded by the item (none when ``seed`` is None)."""
    for k in range(len(_SAMPLES)):
        env = dict(params)
        for i, n in enumerate(names):
            env[n] = _SAMPLES[(k + 3 * i) % len(_SAMPLES)]
        yield env
    if seed is not None:
        rng = random.Random(seed)
        for _ in range(RANDOM_POINTS):
            env = dict(params)
            for n in names:
                v = round(rng.uniform(0.1, 9.0), 3) * rng.choice((-1, 1))
                env[n] = v
            yield env


def _number(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def normalize_expression(text) -> str:
    """Typed text to the generator's expression syntax: ``^`` is power, Arabic digits and × ÷ − work."""
    return text.translate(_DIGITS).translate(_SYMBOLS).replace("^", "**")


def _readable(text) -> bool:
    """Numbers, letters, + - * / ** (unary signs too), brackets and abs round min max. No comparisons, no and/or/not, no strings."""
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, _NODES):
            return False
        if isinstance(node, ast.Constant) and (isinstance(node.value, bool) or not isinstance(node.value, (int, float))):
            return False
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in _CALLS):
            return False
    return True


def grade_expression(spec, params, submission, seed=None) -> dict:
    """``spec``: ``{"expression": reference, "variables": ["x"], "tolerance": rel (default 1e-9)}``.

    ``submission``: ``{"expression": text}``. The reference may use the item's params.
    ``seed`` (the item seed) adds random sample points. A text that cannot be read
    gets ``bad_expression`` (a normal result, not a 400).
    """
    if not isinstance(spec, dict) or not isinstance(params, dict):
        raise GraderSpecError("spec and params must be objects")
    names = _variables(spec, params)
    tol = spec.get("tolerance", 1e-9)
    if isinstance(tol, bool) or not isinstance(tol, (int, float)) or not 0 <= tol <= 0.01:
        raise GraderSpecError("tolerance must be a number from 0 to 0.01")
    ref = []
    for env in _points(names, params, seed):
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
    if not _readable(text):
        return _result(False, 0, {}, "bad_expression")
    ok = True
    for env, want in ref:
        try:
            got = _number(evaluate_expression(text, env))
        except ExpressionError:
            return _result(False, 0, {}, "bad_expression")
        if got is None or not math.isclose(got, want, rel_tol=tol, abs_tol=1e-9):
            ok = False
    return _result(ok, 100 if ok else 0, {"expression": ok}, "correct" if ok else "incorrect")
