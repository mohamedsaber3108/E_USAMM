"""Scenario definition (v2) schema and hand-written validator.

definition = {
    'schema_version': 2,
    'title': str,                       # optional
    'ticks': int 1..MAX_TICKS,          # optional, default DEFAULT_TICKS
    'vars': {name: number},             # required, 1..MAX_VARS
    'equations': {name: expr},          # optional, name must be in vars
    'noise': {name: number >= 0},       # optional, name must be in vars
    'actions': {name: {'var': name, 'min': number, 'max': number}},  # optional
}

validate_definition() returns a list of error strings (empty list = valid).
It never raises on bad input and never evaluates an expression.
"""
import math
import re

from ..core.expr import ExprError, compile_expr

SCHEMA_VERSION = 2
MAX_VARS = 200
MAX_ACTIONS = 100
MAX_TICKS = 1000
DEFAULT_TICKS = 52
MAX_TITLE = 200
MAX_ERRORS = 50   # error strings returned; one more entry says "too many errors"
MAX_VALUE = 1e12  # same bound as engine.core.expr.LIMIT

_NAME = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,63}$')
_RESERVED = {'min', 'max', 'clamp', 'abs', 'sigmoid', 'log', 'exp', 'True', 'False', 'None'}
_TOP_KEYS = {'schema_version', 'title', 'ticks', 'vars', 'equations', 'noise', 'actions'}
_ACTION_KEYS = {'var', 'min', 'max'}


class _Errors(list):
    """List that stops growing after MAX_ERRORS and adds one final entry."""

    def append(self, item):
        if len(self) < MAX_ERRORS:
            super().append(item)
        elif len(self) == MAX_ERRORS:
            super().append('too many errors, more were left out')


def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and abs(x) <= MAX_VALUE


def _bad_name(name):
    return not isinstance(name, str) or not _NAME.match(name) or name in _RESERVED


def validate_definition(d):
    if not isinstance(d, dict):
        return ['definition must be an object']
    errors = _Errors()
    for key in sorted(k for k in d if k not in _TOP_KEYS):
        errors.append(f'unknown key: {str(key)[:50]}')
    if d.get('schema_version') != SCHEMA_VERSION or isinstance(d.get('schema_version'), bool):
        errors.append(f'schema_version must be {SCHEMA_VERSION}')

    title = d.get('title', '')
    if not isinstance(title, str) or len(title) > MAX_TITLE:
        errors.append(f'title must be text up to {MAX_TITLE} characters')

    ticks = d.get('ticks', DEFAULT_TICKS)
    if isinstance(ticks, bool) or not isinstance(ticks, int) or not 1 <= ticks <= MAX_TICKS:
        errors.append(f'ticks must be a whole number from 1 to {MAX_TICKS}')

    variables = d.get('vars')
    names = set()
    if not isinstance(variables, dict) or not variables:
        errors.append('vars must be a non-empty object')
    elif len(variables) > MAX_VARS:
        errors.append(f'vars has more than {MAX_VARS} entries')
    else:
        for name, start in variables.items():
            if _bad_name(name):
                errors.append(f'bad variable name: {str(name)[:50]}')
                continue
            names.add(name)
            if not _is_number(start):
                errors.append(f'vars.{name} must be a finite number')

    equations = d.get('equations', {})
    if not isinstance(equations, dict):
        errors.append('equations must be an object')
    else:
        for name, text in equations.items():
            if name not in names:
                errors.append(f'equation for unknown variable: {str(name)[:50]}')
                continue
            try:
                compile_expr(text, names)
            except ExprError as exc:
                errors.append(f'equations.{name}: {exc}')

    noise = d.get('noise', {})
    if not isinstance(noise, dict):
        errors.append('noise must be an object')
    else:
        for name, amp in noise.items():
            if name not in names:
                errors.append(f'noise for unknown variable: {str(name)[:50]}')
            elif not _is_number(amp) or amp < 0:
                errors.append(f'noise.{name} must be a number, zero or more')

    actions = d.get('actions', {})
    if not isinstance(actions, dict):
        errors.append('actions must be an object')
    elif len(actions) > MAX_ACTIONS:
        errors.append(f'actions has more than {MAX_ACTIONS} entries')
    else:
        for aid, spec in actions.items():
            if _bad_name(aid):
                errors.append(f'bad action name: {str(aid)[:50]}')
            elif not isinstance(spec, dict) or set(spec) != _ACTION_KEYS:
                errors.append(f'actions.{aid} needs exactly var, min and max')
            elif not isinstance(spec['var'], str) or spec['var'] not in names:
                errors.append(f'actions.{aid}.var is not a declared variable')
            elif not (_is_number(spec['min']) and _is_number(spec['max'])) or spec['min'] > spec['max']:
                errors.append(f'actions.{aid} needs numbers with min <= max')
    return list(errors)
