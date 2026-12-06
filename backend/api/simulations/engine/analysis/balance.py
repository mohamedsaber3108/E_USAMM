"""Balance analysis (P04 T9): seeded rollouts of four policies and a publish gate.

The spec carries an optional top-level 'balance' block (the world builder ignores it):
  win     [{'var', 'op' ('>=' or '<='), 'value'}, ..]  all must hold at the last tick
  expert  {lever: value}                               set once, at tick 0
  gate    {'rollouts_min'?, 'passive_max_win_rate'?, 'expert_min_win_rate'?}  (optional)

Policies (every one is deterministic for a given seed):
  passive  no action, ever
  random   each tick, every lever gets a uniform value in its range (own RNG stream)
  greedy   each tick, per lever, the value among {min, middle, max} whose next tick
           gives the best first win variable (one-step look-ahead; the world is
           put back with snapshot_state / restore_state after each trial)
  expert   the fixed levers from the definition

Rollout i uses seed base_seed + i. The gate passes when passive never wins (rate
<= passive_max_win_rate, default 0), the expert wins at least expert_min_win_rate
(default 0.5) and the expert does no worse than random. Nothing here publishes anything.

shortcut: greedy looks one tick ahead on the first win variable only; use a
rollout search if a scenario needs planning over a delay.
"""
import random

from ..actions.decisions import pending_for_tick
from ..actions.levers import resolve_lever
from ..core.world import WorldConfigError
from ..kinds.stocks_flows import StocksFlowsWorld

POLICIES = ('random', 'greedy', 'passive', 'expert')
DEFAULT_ROLLOUTS = 500
MAX_ROLLOUTS = 5000
DEFAULT_BASE_SEED = 1000
_OPS = {'>=': lambda a, b: a >= b, '<=': lambda a, b: a <= b}


def balance_config(spec):
    cfg = spec.get('balance') if isinstance(spec, dict) else None
    if not isinstance(cfg, dict):
        raise WorldConfigError('spec has no balance block')
    win = cfg.get('win')
    names = set(spec['definition']['vars'])
    if not (isinstance(win, list) and win and all(
            isinstance(c, dict) and c.get('var') in names and c.get('op') in _OPS
            and isinstance(c.get('value'), (int, float)) and not isinstance(c.get('value'), bool)
            for c in win)):
        raise WorldConfigError('balance.win needs conditions with var, op and value')
    expert = cfg.get('expert')
    if not isinstance(expert, dict) or not expert:
        raise WorldConfigError('balance.expert needs at least one lever')
    for lever, value in expert.items():
        resolve_lever(spec['definition'], lever, value)  # raises ActionError if bad
    return cfg


def _won(win, state):
    return all(_OPS[c['op']](state[c['var']], c['value']) for c in win)


def _actions_for(policy, world, definition, cfg, rng):
    levers = sorted(definition.get('actions') or {})
    if policy == 'passive':
        return {}
    if policy == 'expert':
        if world.tick != 0:
            return {}
        return {definition['actions'][k]['var']: float(v) for k, v in sorted(cfg['expert'].items())}
    if policy == 'random':
        out = {}
        for lever in levers:
            spec = definition['actions'][lever]
            out[spec['var']] = rng.uniform(spec['min'], spec['max'])
        return out
    # greedy
    target = cfg['win'][0]['var']
    sign = 1 if cfg['win'][0]['op'] == '>=' else -1
    chosen = {}
    for lever in levers:
        spec = definition['actions'][lever]
        best_value, best_score = None, None
        for value in (spec['min'], (spec['min'] + spec['max']) / 2, spec['max']):
            snap = world.snapshot_state()
            trial = dict(chosen)
            trial[spec['var']] = float(value)
            score = sign * world.step(trial)[target]
            world.restore_state(snap)
            if best_score is None or score > best_score:  # ties keep the earlier (lower) value
                best_value, best_score = value, score
        chosen[spec['var']] = float(best_value)
    return chosen


def rollout(spec, policy, seed):
    """One run. Return {'won': bool, 'final': {var: value}}."""
    cfg = balance_config(spec)
    definition = spec['definition']
    world = StocksFlowsWorld.from_spec(spec, seed)
    rng = random.Random(f'balance:{policy}:{seed}')
    for _ in range(definition.get('ticks', 52)):
        world.step(_actions_for(policy, world, definition, cfg, rng))
    return {'won': _won(cfg['win'], world.state), 'final': dict(world.state)}


def _summary(runs, win_vars):
    n = len(runs)
    out = {'rollouts': n, 'win_rate': round(sum(r['won'] for r in runs) / n, 4)}
    for var in win_vars:
        vals = sorted(r['final'][var] for r in runs)
        out[var] = {'mean': round(sum(vals) / n, 4), 'min': round(vals[0], 4),
                    'median': round(vals[n // 2], 4), 'max': round(vals[-1], 4)}
    return out


def analyse(spec, rollouts=DEFAULT_ROLLOUTS, base_seed=DEFAULT_BASE_SEED):
    """Run every policy over `rollouts` seeds and return {'policies', 'gate', ...} (JSON-safe)."""
    if isinstance(rollouts, bool) or not isinstance(rollouts, int) or not 1 <= rollouts <= MAX_ROLLOUTS:
        raise WorldConfigError(f'rollouts must be a whole number from 1 to {MAX_ROLLOUTS}')
    cfg = balance_config(spec)
    win_vars = sorted({c['var'] for c in cfg['win']})
    policies = {}
    for policy in POLICIES:
        runs = [rollout(spec, policy, base_seed + i) for i in range(rollouts)]
        policies[policy] = _summary(runs, win_vars)
    gate_cfg = cfg.get('gate') or {}
    passive_max = gate_cfg.get('passive_max_win_rate', 0.0)
    expert_min = gate_cfg.get('expert_min_win_rate', 0.5)
    checks = {
        'passive_cannot_win': policies['passive']['win_rate'] <= passive_max,
        'expert_can_win': policies['expert']['win_rate'] >= expert_min,
        'expert_not_worse_than_random': policies['expert']['win_rate'] >= policies['random']['win_rate'],
    }
    return {'rollouts': rollouts, 'base_seed': base_seed, 'policies': policies,
            'gate': {'passed': all(checks.values()), 'checks': checks}}
