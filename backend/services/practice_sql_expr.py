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

P14-S2-T01: the SQL does not run in the web process. ``services.practice_sql_runner``
starts ``services.practice_sql_child`` (memory, CPU and wall-clock limits, killed on
time-out); this module never imports sqlite3. The limits above are enforced in the
child. ``expression`` is numeric equality at 8 fixed
and 6 random points, not a symbolic proof. SymPy (ADR-P14-002) needs its own
review and is not added here.
"""

from __future__ import annotations

import ast
import math
import random
import re

from services.practice_generator import ExpressionError, evaluate_expression
from services.practice_graders import GraderSpecError, _bad, _result
from services.practice_sql_runner import RunnerFault, run_queries

MAX_SQL_CHARS = 1000  # same value as practice_sql_child (a test checks)
MAX_SCHEMA_CHARS = 20000
MAX_EXPR_CHARS = 300


# ---------------------------------------------------------------- sql_query
# The SQL itself runs in a child process (services.practice_sql_runner), not here.


class SqlTemplateError(GraderSpecError):
    """The author's schema or reference query does not run. Views say "the question's query failed", not "bad spec"."""


def _execute(schema_sql, queries):
    """Results of ``queries`` on the schema, from the child. Raises GraderSpecError if the schema does not build.

    A child that cannot start, is busy (RunnerBusy) or died before the schema was
    built is an infrastructure fault, not the learner's: it surfaces as RunnerFault.
    """
    ok, results = run_queries(schema_sql, queries)
    if not ok:
        raise SqlTemplateError("schema_sql does not build")
    return results


def _checked_spec(spec):
    """(schema_sql, expected_sql) after the shape checks. Raises GraderSpecError on a bad spec."""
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
    return schema, expected


def _reference(res):
    """(columns, rows) from the child's answer for the author's query."""
    if isinstance(res, RunnerFault):
        raise SqlTemplateError("expected_sql does not run")
    if res[1] is None:
        raise SqlTemplateError("expected_sql gives too many rows")
    return res


def reference_result(spec):
    """(columns, rows) of the author's query. Raises GraderSpecError on a bad spec."""
    schema, expected = _checked_spec(spec)
    return _reference(_execute(schema, [expected])[0])


def sql_rows(spec, sql):
    """(columns, rows) of any query on the template database, or None if it fails. For the validator."""
    res = _execute(spec["schema_sql"], [sql])[0]
    return None if isinstance(res, RunnerFault) else res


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
    schema, expected = _checked_spec(spec)
    if not isinstance(submission, dict):
        return _bad()
    text = submission.get("sql")
    if not isinstance(text, str):
        return _bad()
    if len(text) > MAX_SQL_CHARS:
        return _bad("too_large")
    if not text.strip():
        return _bad("empty")
    # One child answers both queries (the author's first, so a bad spec is told apart from a bad answer).
    ref, got = _execute(schema, [expected, text.strip().rstrip(";")])
    want = _reference(ref)
    if isinstance(got, RunnerFault):
        return _result(False, 0, {}, {"timeout": "sql_timeout", "too_big": "sql_too_big"}.get(got.kind, "sql_error"))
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
