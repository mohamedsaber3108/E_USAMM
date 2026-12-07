"""Decision attribution by re-run (P04-S2-T06).

A decision is {'tick': n, 'actions': {var: value}}. The run with every decision is
the baseline. For each decision, the run is repeated with only that decision left
out, same seed. The effect is baseline final value minus the value without it,
for each tracked variable. The world is deterministic per seed, so the result is
repeatable and noise cancels out.

shortcut: leave-one-out only; two decisions that need each other show up as
two big effects, not one joint effect. Use pairwise runs if that matters.
"""
from ..core.world import WorldConfigError
from ..kinds.stocks_flows import StocksFlowsWorld

MAX_DECISIONS = 100


def _check(spec, decisions):
    if not isinstance(decisions, list) or len(decisions) > MAX_DECISIONS:
        raise WorldConfigError(f'decisions must be a list of at most {MAX_DECISIONS}')
    ticks = spec['definition'].get('ticks', 52)
    for d in decisions:
        t = d.get('tick') if isinstance(d, dict) else None
        if (isinstance(t, bool) or not isinstance(t, int) or not 0 <= t < ticks
                or not isinstance(d.get('actions'), dict)):
            raise WorldConfigError(f'each decision needs a tick from 0 to {ticks - 1} and an actions object')
    return ticks


def _run(spec, seed, decisions, ticks):
    by_tick = {}
    for d in decisions:
        by_tick.setdefault(d['tick'], {}).update(d['actions'])
    world = StocksFlowsWorld.from_spec(spec, seed)
    for t in range(ticks):
        world.step(by_tick.get(t, {}))
    return dict(world.state)


def attribute(spec, seed, decisions, variables=None):
    """Return {'baseline': {var: v}, 'effects': [{'index', 'tick', 'effect': {var: delta}}]}."""
    ticks = _check(spec, decisions)
    names = sorted(spec['definition']['vars'])
    tracked = names if variables is None else list(variables)
    if any(v not in names for v in tracked):
        raise WorldConfigError('unknown variable to track')
    baseline = _run(spec, seed, decisions, ticks)
    effects = []
    for i, d in enumerate(decisions):
        without = _run(spec, seed, decisions[:i] + decisions[i + 1:], ticks)
        effects.append({'index': i, 'tick': d['tick'],
                        'effect': {v: round(baseline[v] - without[v], 6) for v in tracked}})
    return {'baseline': {v: baseline[v] for v in tracked}, 'effects': effects}
