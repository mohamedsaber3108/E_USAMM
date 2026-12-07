"""P05 T9: what-if forecast. Seeded rollouts from the current state, nothing is saved.

Each plan is a set of lever values applied at the current tick. For each plan, N runs
play the rest of the scenario. Run i uses the same random numbers in every plan
(common random numbers), so plans are compared fairly. The same input gives the same
output. Nothing is written to the decision log and the real world is not changed.

shortcut: runs happen inside the request (at most MAX_PLANS * MAX_RUNS * remaining ticks
steps); move to an rq job if scenarios get longer or more plans are allowed.
"""
import copy

from ..engine.actions import decisions
from ..engine.actions.levers import ActionError, resolve_lever
from ..engine.core.rng import derive_seed
from ..engine.events.engine import STREAM as EVENTS_STREAM
from ..engine.kinds.stocks_flows import StocksFlowsWorld

MAX_PLANS = 3
DEFAULT_RUNS = 20
MAX_RUNS = 50
MAX_NAME = 40


def parse_plans(definition, raw):
    """Return [{'name', 'values': {var: value}}]. Bad input raises ActionError (HTTP 400)."""
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_PLANS:
        raise ActionError(f'plans must be a list of 1 to {MAX_PLANS} plans')
    plans = []
    for i, p in enumerate(raw):
        if not isinstance(p, dict):
            raise ActionError('each plan must be an object')
        actions = p.get('actions', {})
        if not isinstance(actions, dict):
            raise ActionError('plan actions must be an object {lever: value}')
        name = p.get('name')
        if name is None:
            name = f'plan {i + 1}'
        if not isinstance(name, str) or not name.strip() or len(name) > MAX_NAME:
            raise ActionError(f'plan name must be 1 to {MAX_NAME} characters')
        values = {}
        for lever in sorted(actions):
            var, value = resolve_lever(definition, lever, actions[lever])
            values[var] = value
        plans.append({'name': name.strip(), 'values': values})
    return plans


def parse_runs(raw):
    if raw is None:
        return DEFAULT_RUNS
    if isinstance(raw, bool) or not isinstance(raw, int) or not 1 <= raw <= MAX_RUNS:
        raise ActionError(f'runs must be a whole number from 1 to {MAX_RUNS}')
    return raw


def _band(values):
    vals = sorted(values)
    n = len(vals)
    pick = lambda q: vals[min(n - 1, int(q * n))]  # noqa: E731  nearest rank, no interpolation
    return {'median': round(vals[n // 2], 4), 'low': round(pick(0.1), 4), 'high': round(pick(0.9), 4)}


def forecast(spec, session_seed, session_id, log, world, plans, runs):
    """`world` is the real world at the current tick (it is only read). Return the result dict."""
    definition = spec['definition']
    total = definition.get('ticks', 52)
    left = total - world.tick
    if left < 1:
        raise ActionError('no ticks are left to forecast')
    snap = copy.deepcopy(world.snapshot_state())
    already = decisions.pending_for_tick(log, definition, world.tick)  # chosen for this tick already
    out = []
    for plan in plans:
        finals = []
        for i in range(runs):
            w = StocksFlowsWorld.from_spec(spec, session_seed, session_id=session_id)
            w.restore_state(copy.deepcopy(snap))
            for name in ('noise', EVENTS_STREAM):  # new random numbers for this run, same in every plan
                w.rng.stream(name).seed(derive_seed(session_seed or 0, f'forecast:{i}:{name}'))
            first = dict(already)
            first.update(plan['values'])
            w.step(first)
            for _ in range(left - 1):
                w.step({})
            finals.append(w.state)
        out.append({'name': plan['name'],
                    'final': {var: _band([f[var] for f in finals]) for var in sorted(finals[0])}})
    return {'from_tick': world.tick, 'to_tick': total, 'runs': runs, 'plans': out}
