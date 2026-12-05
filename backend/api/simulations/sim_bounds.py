"""Bounds for numbers that an AI reply writes into simulation state (P04 task 1).

Every AI-parsed number passes through here before it is saved. Rules:

* Not a real number (string, None, bool, list, NaN, inf) -> treated as "no
  change" (delta 0) or as 0 (score). One warning is logged.
* KPI: if the KPI declares ``min`` and/or ``max`` (ProfessionProfile.kpis),
  the new value is clamped to them. If it declares no range, one step may
  move the value by at most max(25% of |current value|, KPI_MIN_STEP), and
  the value stays inside +/- ABS_LIMIT.
* Trust: one step moves at most +/- TRUST_MAX_STEP (the prompt asks for
  -10..+10); the result stays in 0..100.
* Score: 0..max score of the task or phase.
* Resource: the resource's own ``min``/``max`` (resources_config) if set,
  else 0..RESOURCE_CAP. Never below 0.

Valid in-range values are returned unchanged. Logs name the field only,
never learner or AI text.
"""
import logging
import math
from decimal import Decimal

logger = logging.getLogger(__name__)

KPI_STEP_FRACTION = 0.25
KPI_MIN_STEP = 5.0
ABS_LIMIT = 1_000_000.0
TRUST_MIN, TRUST_MAX, TRUST_MAX_STEP = 0, 100, 10
RESOURCE_CAP = 1_000_000.0
NUMBER_LIMIT = 10**18  # AI numbers beyond this are ignored, not clamped
JSON_MAX_KEYS = 50
JSON_MAX_KEY_LEN = 64
JSON_MAX_STR = 2000
JSON_MAX_ITEMS = 20
JSON_MAX_DEPTH = 5
WORLD_LOG_MAX = 100  # keep the newest 100 world_log entries


def as_number(value):
    """Return value as a finite int/float, or None. Bool and strings are rejected."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return None
    if isinstance(value, Decimal):
        if not value.is_finite() or abs(value) > NUMBER_LIMIT:
            return None
        return float(value)
    if isinstance(value, int):
        # check before any float conversion: float(10**400) raises OverflowError
        return None if abs(value) > NUMBER_LIMIT else value
    if not math.isfinite(value) or abs(value) > NUMBER_LIMIT:
        return None
    return value


def _clamp(value, low, high):
    return max(low, min(high, value))


def _warn(field, reason):
    logger.warning('sim_bounds: %s %s', field, reason)


def as_dict(value):
    return value if isinstance(value, dict) else {}


def clamp_score(value, max_score):
    """AI score -> number in 0..max_score (non-numbers become 0)."""
    cap = as_number(max_score)
    cap = 0 if cap is None or cap < 0 else cap
    num = as_number(value)
    if num is None:
        _warn('score', 'not a number, set to 0')
        return 0
    out = _clamp(num, 0, cap)
    if out != num:
        _warn('score', 'out of range, clamped')
    return out


def _kpi_def(kpi_defs, kpi_id):
    for kpi in kpi_defs or []:
        if isinstance(kpi, dict) and kpi.get('id') == kpi_id:
            return kpi
    return {}


def apply_kpi_delta(current, delta, kpi_def=None, field='kpi'):
    """Return current + delta, bounded. Bad delta -> current unchanged."""
    cur = as_number(current)
    if cur is None:
        _warn(field, 'current value is not a number, reset to 0')
        cur = 0
    d = as_number(delta)
    if d is None:
        _warn(field, 'change is not a number, ignored')
        return cur
    kpi_def = kpi_def or {}
    low, high = as_number(kpi_def.get('min')), as_number(kpi_def.get('max'))
    if low is None and high is None:
        step = max(abs(cur) * KPI_STEP_FRACTION, KPI_MIN_STEP)
        d2 = _clamp(d, -step, step)
        low, high = -ABS_LIMIT, ABS_LIMIT
    else:
        d2 = d
        low = -ABS_LIMIT if low is None else low
        high = ABS_LIMIT if high is None else high
    new = _clamp(cur + d2, low, high)
    if new != cur + d:
        _warn(field, 'clamped')
    return new


def apply_kpi_changes(kpi_values, changes, kpi_defs):
    """Apply a {kpi_id: delta} dict to kpi_values in place.

    Unknown KPI ids are skipped. Returns the dict of changes really applied
    (new - old) so the response can show true numbers.
    """
    applied = {}
    for kpi_id, delta in as_dict(changes).items():
        if kpi_id not in kpi_values:
            continue
        try:
            old = kpi_values[kpi_id]
            new = apply_kpi_delta(old, delta, _kpi_def(kpi_defs, kpi_id), 'kpi_change')
            old_n = as_number(old) or 0
            applied[kpi_id] = new - old_n
            kpi_values[kpi_id] = new
        except Exception:
            logger.warning('sim_bounds: kpi_change failed, old value kept')
    return applied


def apply_kpi_updates(kpi_values, updates, kpi_defs):
    """Apply {kpi_id: new_value} (absolute values from advance_world).

    Same bounds as a delta of (new - current). Unknown ids are skipped.
    """
    for kpi_id, new_value in as_dict(updates).items():
        if kpi_id not in kpi_values:
            continue
        try:
            target = as_number(new_value)
            if target is None:
                _warn('kpi_update', 'not a number, ignored')
                continue
            cur = as_number(kpi_values[kpi_id]) or 0
            kpi_values[kpi_id] = apply_kpi_delta(
                cur, target - cur, _kpi_def(kpi_defs, kpi_id), 'kpi_update')
        except Exception:
            logger.warning('sim_bounds: kpi_update failed, old value kept')


def apply_trust(current, delta):
    """Return trust 0..100 after a step of at most +/-10."""
    cur = as_number(current)
    if cur is None:
        _warn('trust', 'current value is not a number, reset to 50')
        cur = 50
    cur = _clamp(cur, TRUST_MIN, TRUST_MAX)
    d = as_number(delta)
    if d is None:
        _warn('trust', 'change is not a number, ignored')
        return cur
    d2 = _clamp(d, -TRUST_MAX_STEP, TRUST_MAX_STEP)
    new = _clamp(cur + d2, TRUST_MIN, TRUST_MAX)
    if d2 != d:
        _warn('trust', 'step clamped')
    return new


def apply_resource_changes(resources_state, changes, resources_config):
    """Apply {resource_id: delta} in place. Unknown ids skipped."""
    defs = {r.get('id'): r for r in (resources_config or []) if isinstance(r, dict)}
    for res_id, delta in as_dict(changes).items():
        if res_id not in resources_state:
            continue
        try:
            cur = as_number(resources_state[res_id])
            if cur is None:
                _warn('resource', 'current value is not a number, reset to 0')
                cur = 0
            d = as_number(delta)
            if d is None:
                _warn('resource', 'change is not a number, ignored')
                resources_state[res_id] = cur
                continue
            rdef = defs.get(res_id, {})
            low = as_number(rdef.get('min'))
            high = as_number(rdef.get('max'))
            low = 0 if low is None or low < 0 else low
            high = RESOURCE_CAP if high is None else min(high, RESOURCE_CAP)
            new = _clamp(cur + d, low, high)
            if new != cur + d:
                _warn('resource', 'clamped')
            resources_state[res_id] = new
        except Exception:
            logger.warning('sim_bounds: resource change failed, old value kept')


def scrub_json(value):
    """Replace NaN/inf floats (not storable in JSON columns) with None, deeply."""
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: scrub_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub_json(v) for v in value]
    return value


def cap_json(value, depth=1):
    """Scrub NaN/inf and bound size of AI JSON before it is stored.

    At most JSON_MAX_KEYS keys per dict (keys cut to JSON_MAX_KEY_LEN chars),
    strings cut to JSON_MAX_STR, lists cut to JSON_MAX_ITEMS, and containers
    deeper than JSON_MAX_DEPTH levels become None.
    """
    if isinstance(value, Decimal):
        value = as_number(value)
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, str):
        return value[:JSON_MAX_STR]
    if isinstance(value, (dict, list, tuple)):
        if depth > JSON_MAX_DEPTH:
            return None
        if isinstance(value, dict):
            out = {}
            for k, v in list(value.items())[:JSON_MAX_KEYS]:
                out[str(k)[:JSON_MAX_KEY_LEN]] = cap_json(v, depth + 1)
            return out
        return [cap_json(v, depth + 1) for v in list(value)[:JSON_MAX_ITEMS]]
    return value


def append_world_log(log, entry):
    """Append entry to log (a list) and keep only the newest WORLD_LOG_MAX."""
    log = list(log) if isinstance(log, list) else []
    log.append(cap_json(entry))
    return log[-WORLD_LOG_MAX:]
