"""P14 T3: pure-Python practice item generator (ADR-P14-002).

Takes plain dicts, never Django models. Seeded, deterministic, and runs no
stored Python: expressions go through a small whitelist evaluator built on
``ast``. ``eval`` and ``exec`` are never used.

shortcut: not a full math engine (no sympy, no symbolic work); upgrade when
the ``expression`` family is scheduled.
"""

from __future__ import annotations

import ast
import hashlib
import json
import random
import re
from decimal import Decimal, InvalidOperation

MAX_EXPR_CHARS = 300
MAX_NODES = 80
MAX_STRING = 64
MAX_EXPONENT = 32
MAX_ABS = 10 ** 15
MAX_INT_LITERAL = 10 ** 12
MAX_GRID = 1_000_000
MAX_PARAMS = 20
MAX_TRIES = 50
MAX_STEM_CHARS = 5000

_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SLOT_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


class GeneratorError(ValueError):
    """Base class for every error raised here."""


class ExpressionError(GeneratorError):
    """The expression is not allowed or cannot be evaluated."""


class SchemaError(GeneratorError):
    """param_schema, constraints or a stem is malformed."""


class ConstraintError(GeneratorError):
    """No param set met the constraints within the retry limit."""


_FUNCS = {"abs": abs, "round": round, "min": min, "max": max}

_BIN = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.FloorDiv: lambda a, b: a // b,
    ast.Mod: lambda a, b: a % b,
}
_CMP = {
    ast.Eq: lambda a, b: a == b,
    ast.NotEq: lambda a, b: a != b,
    ast.Lt: lambda a, b: a < b,
    ast.LtE: lambda a, b: a <= b,
    ast.Gt: lambda a, b: a > b,
    ast.GtE: lambda a, b: a >= b,
}


def _check_size(v):
    if isinstance(v, str):
        if len(v) > MAX_STRING:
            raise ExpressionError("string too long")
    elif isinstance(v, float):
        if v != v or abs(v) > MAX_ABS:
            raise ExpressionError("number out of range")
    elif isinstance(v, int):
        if abs(v) > MAX_ABS:
            raise ExpressionError("number out of range")
    return v


def evaluate_expression(expression: str, params: dict):
    """Evaluate ``expression`` over ``params`` with a strict whitelist.

    Allowed: numbers, short strings, True/False, param names, ``+ - * / // % **``
    (exponent limited), unary ``+ - not``, comparisons, ``and``/``or``, and the
    calls ``abs round min max``. Everything else raises ExpressionError.
    """
    if not isinstance(expression, str) or not expression.strip():
        raise ExpressionError("expression must be a non-empty string")
    if len(expression) > MAX_EXPR_CHARS:
        raise ExpressionError("expression too long")
    try:
        tree = ast.parse(expression.strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        raise ExpressionError("expression has a syntax error") from None
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise ExpressionError("expression too complex")
    try:
        return _ev(tree.body, params)
    except ExpressionError:
        raise
    except (ZeroDivisionError, OverflowError, TypeError, ValueError):
        raise ExpressionError("expression cannot be evaluated") from None
    except RecursionError:
        raise ExpressionError("expression too deep") from None


def _ev(node, env):
    if isinstance(node, ast.Constant):
        v = node.value
        if isinstance(v, str):
            return _check_size(v)
        if isinstance(v, bool):
            return v
        if isinstance(v, int):
            if abs(v) > MAX_INT_LITERAL:
                raise ExpressionError("number literal too large")
            return v
        if isinstance(v, float):
            return _check_size(v)
        raise ExpressionError("constant type not allowed")
    if isinstance(node, ast.Name):
        if node.id.startswith("__") or node.id not in env:
            raise ExpressionError("unknown name: %s" % node.id[:40])
        return env[node.id]
    if isinstance(node, ast.UnaryOp):
        v = _ev(node.operand, env)
        if isinstance(node.op, ast.USub):
            return _check_size(-v)
        if isinstance(node.op, ast.UAdd):
            return _check_size(+v)
        if isinstance(node.op, ast.Not):
            return not v
        raise ExpressionError("operator not allowed")
    if isinstance(node, ast.BinOp):
        a = _ev(node.left, env)
        b = _ev(node.right, env)
        if isinstance(a, str) or isinstance(b, str):
            raise ExpressionError("arithmetic on strings is not allowed")
        if isinstance(node.op, ast.Pow):
            if abs(b) > MAX_EXPONENT:
                raise ExpressionError("exponent too large")
            if isinstance(a, int) and isinstance(b, int) and b >= 0 and abs(a) > 1:
                if abs(b) * abs(a).bit_length() > 64:
                    raise ExpressionError("power result too large")
            r = a ** b
            if isinstance(r, complex):
                raise ExpressionError("complex result not allowed")
            return _check_size(r)
        fn = _BIN.get(type(node.op))
        if fn is None:
            raise ExpressionError("operator not allowed")
        return _check_size(fn(a, b))
    if isinstance(node, ast.Compare):
        left = _ev(node.left, env)
        for op, comp in zip(node.ops, node.comparators):
            fn = _CMP.get(type(op))
            if fn is None:
                raise ExpressionError("comparison not allowed")
            right = _ev(comp, env)
            if not fn(left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.BoolOp):
        result = None
        for value in node.values:
            result = _ev(value, env)
            if isinstance(node.op, ast.And) and not result:
                return result
            if isinstance(node.op, ast.Or) and result:
                return result
        return result
    if isinstance(node, ast.Call):
        if (
            not isinstance(node.func, ast.Name)
            or node.func.id not in _FUNCS
            or node.keywords
            or not node.args
            or len(node.args) > 8
        ):
            raise ExpressionError("call not allowed")
        args = [_ev(a, env) for a in node.args]
        if any(isinstance(a, str) for a in args):
            raise ExpressionError("call on strings is not allowed")
        if node.func.id == "round" and len(args) > 2:
            raise ExpressionError("call not allowed")
        if node.func.id == "round" and len(args) == 2:
            if not isinstance(args[1], int) or not -10 <= args[1] <= 10:
                raise ExpressionError("round digits out of range")
        if node.func.id == "abs" and len(args) != 1:
            raise ExpressionError("call not allowed")
        return _check_size(_FUNCS[node.func.id](*args))
    raise ExpressionError("syntax not allowed: %s" % type(node).__name__)


# ---------------------------------------------------------------- seed


def make_seed(user_id, template_id, attempt_no) -> int:
    """sha256 of (user_id, template_id, attempt_no) as an int."""
    raw = json.dumps([str(user_id), str(template_id), int(attempt_no)])
    return int.from_bytes(hashlib.sha256(raw.encode("utf-8")).digest(), "big")


# ---------------------------------------------------------------- schema


def _dec(value, what):
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise SchemaError("%s must be a number" % what) from None
    if not d.is_finite():
        raise SchemaError("%s must be a finite number" % what)
    return d


def _int(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise SchemaError("%s must be an integer" % what)
    if abs(value) > MAX_ABS:
        raise SchemaError("%s out of range" % what)
    return value


def _normalize_schema(param_schema) -> list:
    if not isinstance(param_schema, list) or not param_schema:
        raise SchemaError("param_schema must be a non-empty list")
    if len(param_schema) > MAX_PARAMS:
        raise SchemaError("too many params")
    out, seen = [], set()
    for spec in param_schema:
        if not isinstance(spec, dict):
            raise SchemaError("each param must be an object")
        name = spec.get("name")
        if not isinstance(name, str) or not _NAME_RE.match(name) or name.startswith("__"):
            raise SchemaError("bad param name")
        if name in seen or name in _FUNCS or name in ("True", "False"):
            raise SchemaError("duplicate or reserved param name: %s" % name)
        seen.add(name)
        kind = spec.get("kind")
        if kind == "int":
            lo, hi = _int(spec.get("min"), name + ".min"), _int(spec.get("max"), name + ".max")
            if lo > hi:
                raise SchemaError("%s: min is above max" % name)
            out.append((name, "int", (lo, hi)))
        elif kind == "decimal":
            lo, hi = _dec(spec.get("min"), name + ".min"), _dec(spec.get("max"), name + ".max")
            step = _dec(spec.get("step"), name + ".step")
            if step <= 0 or lo > hi:
                raise SchemaError("%s: bad min, max or step" % name)
            if max(abs(lo), abs(hi)) > MAX_ABS:
                raise SchemaError("%s out of range" % name)
            count = int((hi - lo) // step)
            if count > MAX_GRID:
                raise SchemaError("%s: too many steps" % name)
            places = max(0, -step.as_tuple().exponent, -lo.as_tuple().exponent)
            out.append((name, "decimal", (lo, step, count, places)))
        elif kind == "choice":
            values = spec.get("values")
            if not isinstance(values, list) or not values:
                raise SchemaError("%s: values must be a non-empty list" % name)
            for v in values:
                if isinstance(v, bool) or not isinstance(v, (int, float, str)):
                    raise SchemaError("%s: choice values must be numbers or text" % name)
                if isinstance(v, str) and len(v) > MAX_STRING:
                    raise SchemaError("%s: choice text too long" % name)
                if isinstance(v, (int, float)) and abs(v) > MAX_ABS:
                    raise SchemaError("%s: choice number out of range" % name)
            out.append((name, "choice", list(values)))
        else:
            raise SchemaError("%s: unknown kind" % name)
    return out


def _draw(rng, schema):
    params, shown = {}, {}
    for name, kind, data in schema:
        if kind == "int":
            params[name] = rng.randint(*data)
            shown[name] = str(params[name])
        elif kind == "decimal":
            lo, step, count, places = data
            d = lo + step * rng.randint(0, count)
            params[name] = float(d)
            shown[name] = "{:.{p}f}".format(d, p=places)
        else:
            v = rng.choice(data)
            params[name] = v
            shown[name] = str(v)
    return params, shown


def render_stem(stem, shown: dict, what="stem") -> str:
    """Fill ``{name}`` slots. A slot with no param raises SchemaError."""
    if not isinstance(stem, str) or not stem.strip():
        raise SchemaError("%s must be a non-empty string" % what)
    if len(stem) > MAX_STEM_CHARS:
        raise SchemaError("%s too long" % what)
    missing = sorted({m for m in _SLOT_RE.findall(stem) if m not in shown})
    if missing:
        raise SchemaError("%s uses unknown slots: %s" % (what, ", ".join(missing)))
    return _SLOT_RE.sub(lambda m: shown[m.group(1)], stem)


def generate_instance(
    *, template_id, user_id, attempt_no, param_schema, constraints=(), stem, stem_ar,
    max_tries=MAX_TRIES,
) -> dict:
    """Build one instance. Same inputs always give the same output.

    Returns ``{"seed", "params", "stem", "stem_ar", "tries"}``. ``params`` holds
    plain numbers and text. Raises SchemaError for a bad template and
    ConstraintError when no draw meets every constraint.
    """
    schema = _normalize_schema(param_schema)
    if isinstance(constraints, str) or constraints is None:
        constraints = [constraints] if constraints else []
    if not isinstance(constraints, (list, tuple)) or len(constraints) > 20:
        raise SchemaError("constraints must be a short list of expressions")
    if not isinstance(max_tries, int) or not 1 <= max_tries <= 1000:
        raise SchemaError("max_tries out of range")
    seed = make_seed(user_id, template_id, attempt_no)
    rng = random.Random(seed)
    for attempt in range(1, max_tries + 1):
        params, shown = _draw(rng, schema)
        if all(evaluate_expression(c, params) is True for c in constraints):
            return {
                "seed": seed,
                "params": params,
                "stem": render_stem(stem, shown, "stem"),
                "stem_ar": render_stem(stem_ar, shown, "stem_ar"),
                "tries": attempt,
            }
    raise ConstraintError(
        "no params met the constraints after %d tries; check the template" % max_tries
    )
