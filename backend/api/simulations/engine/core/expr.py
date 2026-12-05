"""Safe expression evaluator (ADR-P04-001).

Parses with the standard `ast` module and walks only allow-listed nodes.
Attributes, subscripts, lambdas, comprehensions, strings, imports and calls
outside FUNCTIONS are rejected at compile time, never executed.
"""
import ast
import math

MAX_LENGTH = 500
MAX_DEPTH = 20
LIMIT = 1e12  # results are clamped to +-LIMIT so no inf/NaN leaks out


class ExprError(ValueError):
    pass


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def _sigmoid(x):
    x = _clamp(x, -60.0, 60.0)
    return 1.0 / (1.0 + math.exp(-x))


def _exp(x):
    return math.exp(_clamp(x, -60.0, 60.0))


def _log(x):
    return math.log(x) if x > 0 else 0.0


FUNCTIONS = {
    'min': min,
    'max': max,
    'clamp': _clamp,
    'abs': abs,
    'sigmoid': _sigmoid,
    'log': _log,
    'exp': _exp,
}

_BINOPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b if b != 0 else 0.0,
    ast.Pow: lambda a, b: _safe_pow(a, b),
}
_CMPOPS = {
    ast.Lt: lambda a, b: a < b,
    ast.LtE: lambda a, b: a <= b,
    ast.Gt: lambda a, b: a > b,
    ast.GtE: lambda a, b: a >= b,
    ast.Eq: lambda a, b: a == b,
    ast.NotEq: lambda a, b: a != b,
}


def _safe_pow(a, b):
    if abs(b) > 64:
        raise ExprError('exponent too large')
    try:
        r = a ** b
    except (OverflowError, ZeroDivisionError):
        return 0.0
    if isinstance(r, complex):
        return 0.0
    return r


def _check(node, names, depth=0):
    if depth > MAX_DEPTH:
        raise ExprError('expression too deep')
    d = depth + 1
    if isinstance(node, ast.Expression):
        _check(node.body, names, d)
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ExprError('only numbers are allowed')
    elif isinstance(node, ast.Name):
        if node.id not in names:
            raise ExprError(f'unknown name: {node.id}')
    elif isinstance(node, ast.BinOp):
        if type(node.op) not in _BINOPS:
            raise ExprError('operator not allowed')
        _check(node.left, names, d)
        _check(node.right, names, d)
    elif isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, (ast.USub, ast.UAdd, ast.Not)):
            raise ExprError('operator not allowed')
        _check(node.operand, names, d)
    elif isinstance(node, ast.BoolOp):
        for v in node.values:
            _check(v, names, d)
    elif isinstance(node, ast.Compare):
        if any(type(o) not in _CMPOPS for o in node.ops):
            raise ExprError('comparison not allowed')
        _check(node.left, names, d)
        for c in node.comparators:
            _check(c, names, d)
    elif isinstance(node, ast.IfExp):
        for part in (node.test, node.body, node.orelse):
            _check(part, names, d)
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS:
            raise ExprError('call not allowed')
        if node.keywords:
            raise ExprError('keyword arguments not allowed')
        for a in node.args:
            _check(a, names, d)
    else:
        raise ExprError(f'{type(node).__name__} not allowed')


def compile_expr(text, names):
    """Validate `text` against declared variable `names`; return the checked AST."""
    if not isinstance(text, str) or not text.strip():
        raise ExprError('empty expression')
    if len(text) > MAX_LENGTH:
        raise ExprError('expression too long')
    try:
        tree = ast.parse(text.strip(), mode='eval')
    except SyntaxError as exc:
        raise ExprError('syntax error') from exc
    _check(tree, set(names))
    return tree


def _eval(node, env):
    if isinstance(node, ast.Expression):
        return _eval(node.body, env)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.BinOp):
        return _BINOPS[type(node.op)](_eval(node.left, env), _eval(node.right, env))
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, env)
        if isinstance(node.op, ast.Not):
            return not v
        return -v if isinstance(node.op, ast.USub) else +v
    if isinstance(node, ast.BoolOp):
        vals = (_eval(v, env) for v in node.values)
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if isinstance(node, ast.Compare):
        left = _eval(node.left, env)
        for op, comp in zip(node.ops, node.comparators):
            right = _eval(comp, env)
            if not _CMPOPS[type(op)](left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.IfExp):
        return _eval(node.body if _eval(node.test, env) else node.orelse, env)
    if isinstance(node, ast.Call):
        return FUNCTIONS[node.func.id](*[_eval(a, env) for a in node.args])
    raise ExprError('not allowed')  # unreachable after compile_expr


def evaluate(text_or_tree, env):
    """Evaluate a checked expression. Numeric results are finite and clamped."""
    tree = text_or_tree if isinstance(text_or_tree, ast.AST) else compile_expr(text_or_tree, env.keys())
    result = _eval(tree, env)
    if isinstance(result, bool):
        return result
    if isinstance(result, complex) or result != result:  # complex or NaN
        return 0.0
    return _clamp(result, -LIMIT, LIMIT)
