"""Levers: the actions a definition allows (definition['actions'] = {id: {var, min, max}}).

A lever sets its variable to a value inside [min, max]. A value outside the range
is refused here with ActionError (the API answers 400); it is never clamped
silently, so the learner sees why. World.step clamps again as a second guard.
"""
import math


class ActionError(ValueError):
    pass


def resolve_lever(definition, lever_id, value):
    """Return (variable, float value) for a lever, or raise ActionError."""
    levers = definition.get('actions') or {}
    if not isinstance(lever_id, str) or lever_id not in levers:
        raise ActionError('unknown action')
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ActionError('value must be a finite number')
    if isinstance(value, float) and not math.isfinite(value):  # math.isfinite(10**400) overflows
        raise ActionError('value must be a finite number')
    spec = levers[lever_id]
    if not spec['min'] <= value <= spec['max']:  # int and float compare exactly, no overflow
        raise ActionError(f'value must be from {spec["min"]} to {spec["max"]}')
    return spec['var'], float(value)
