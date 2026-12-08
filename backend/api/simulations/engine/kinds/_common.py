"""Small helpers shared by the P25 kinds (numbers, action check, param check, RNG save/load)."""
import math

from ..core.world import WorldConfigError


def num(x):
    """True for a finite int or float. Bool, NaN and infinity are not numbers here."""
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def clean_actions(actions):
    """None means no action. Anything else must be an object, or it is a validation error."""
    if actions is None:
        return {}
    if not isinstance(actions, dict):
        raise WorldConfigError('actions must be an object')
    return actions


def check_params(params, bounds, defaults):
    """Return error strings for a params object: unknown keys, out-of-range or non-number values."""
    if not isinstance(params, dict):
        return ['params must be an object']
    errors = [f'unknown param: {str(k)[:50]}' for k in sorted(k for k in params if k not in bounds)]
    for k, (lo, hi) in bounds.items():
        if k in params and not (num(params[k]) and lo <= params[k] <= hi):
            errors.append(f'{k} must be a number from {lo} to {hi}')
    return errors


def dump_rng(rng, names):
    """JSON-safe positions of the named streams."""
    out = {}
    for name in names:
        version, internal, gauss = rng.stream(name).getstate()
        out[name] = [version, list(internal), gauss]
    return out


def load_rng(rng, dump):
    for name, (version, internal, gauss) in dump.items():
        rng.stream(name).setstate((version, tuple(internal), gauss))
