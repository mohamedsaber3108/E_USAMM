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


# Params that count things. A fraction here (12.7 ticks) used to be cut by int() without a word.
INT_PARAMS = frozenset({
    'agents', 'contacts', 'max_ticks', 'rounds', 'echelons', 'player', 'lead_time',
    'demand_step_tick', 'max_servers', 'start_servers', 'queue_cap', 'patience', 'sla_ticks',
    'max_turns', 'max_submissions', 'max_rounds', 'budget',
})


def check_params(params, bounds, defaults):
    """Return error strings for a params object: unknown keys, out-of-range or non-number values.

    Count params (INT_PARAMS) must also be whole numbers (3 or 3.0, not 3.5).
    """
    if not isinstance(params, dict):
        return ['params must be an object']
    errors = [f'unknown param: {str(k)[:50]}' for k in sorted(k for k in params if k not in bounds)]
    for k, (lo, hi) in bounds.items():
        if k in params and not (num(params[k]) and lo <= params[k] <= hi):
            errors.append(f'{k} must be a number from {lo} to {hi}')
        elif k in params and k in INT_PARAMS and params[k] != int(params[k]):
            errors.append(f'{k} must be a whole number')
    return errors


def public_state(snap):
    """A learner-safe copy of a snapshot_state() result: no '_engine' (RNG positions, hidden state).

    Use this for anything that leaves the server. Other hidden keys named in HIDDEN_KEYS are cut too.
    """
    if not isinstance(snap, dict):
        raise WorldConfigError('snapshot must be an object')
    return {k: v for k, v in snap.items() if k != '_engine' and k not in HIDDEN_KEYS}


HIDDEN_KEYS = frozenset({'rng', 'truth'})


def restore_checked(world, snap):
    """Restore a world from a stored snapshot. Old or damaged snapshots raise WorldConfigError.

    A snapshot without '_engine' (made before restore_state existed) cannot be restored
    exactly, so it is refused with a clear error and not a KeyError.
    """
    if not isinstance(snap, dict) or not isinstance(snap.get('_engine'), dict):
        raise WorldConfigError('snapshot has no engine state; it is too old to restore')
    try:
        world.restore_state(snap)
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise WorldConfigError(f'snapshot is damaged or from an older version ({type(exc).__name__})') from exc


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
