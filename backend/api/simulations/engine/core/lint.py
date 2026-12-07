"""Expression linter and author spec (P04-S2-T11, ADR-P04-001).

`lint_expression` never evaluates anything. It reuses the same checker the engine
uses (core/expr.py), so what passes here compiles in the engine. On top of the
engine's first error it lists every name that is not declared, with the allowed
names, so an author sees all the problems at once.
"""
import ast

from .expr import ARITY, FUNCTIONS, ExprError, compile_expr

OPERATORS = ['+', '-', '*', '/', '**', 'and', 'or', 'not', '<', '<=', '>', '>=', '==', '!=',
             'a if cond else b']


def author_spec():
    """The language an author may use, as plain data (JSON-safe)."""
    return {
        'functions': {name: {'min_args': ARITY[name][0], 'max_args': ARITY[name][1]}
                      for name in sorted(FUNCTIONS)},
        'operators': OPERATORS,
        'values': 'numbers and declared variable names only',
        'not_allowed': ['text', 'attributes', 'indexing', 'lambda', 'comprehension', 'import',
                        'keyword arguments', 'calls other than the listed functions'],
    }


def lint_expression(text, names):
    """Return {'ok': bool, 'errors': [str], 'unknown_names': [str], 'allowed_names': [str]}."""
    allowed = sorted(str(n) for n in names)
    errors, unknown = [], []
    if isinstance(text, str) and text.strip():
        try:
            tree = ast.parse(text.strip(), mode='eval')
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and node.id not in FUNCTIONS and node.id not in allowed:
                    if node.id not in unknown:
                        unknown.append(node.id)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            pass  # compile_expr below reports the syntax error
    if unknown:
        errors.extend(f'unknown name: {n}' for n in sorted(unknown))
    try:
        compile_expr(text, allowed)
    except ExprError as exc:
        if not str(exc).startswith('unknown name'):
            errors.append(str(exc))
    return {'ok': not errors, 'errors': errors, 'unknown_names': sorted(unknown), 'allowed_names': allowed}


def lint_definition(definition):
    """Lint every equation of a definition. Return {expression_label: result} for the failing ones."""
    names = set((definition or {}).get('vars') or {})
    out = {}
    for var, text in sorted(((definition or {}).get('equations') or {}).items()):
        res = lint_expression(text, names)
        if not res['ok']:
            out[f'equations.{var}'] = res
    return out
