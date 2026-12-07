"""Expert policy for comparison (P04-S2-T07).

The expert is the fixed lever setting in the definition's balance.expert block.
`run_expert` returns the expert's tick-by-tick path for one seed, so a debrief
can show it next to the learner's path on the same seed. `expert_win_rate`
checks the bar: the expert should win at least 80% of seeded rollouts.
"""
import random

from ..core.world import WorldConfigError
from ..kinds.stocks_flows import StocksFlowsWorld
from .balance import _actions_for, _won, balance_config, rollout

WIN_BAR = 0.8
MAX_ROLLOUTS = 1000


def run_expert(spec, seed):
    """Return {'won': bool, 'path': [state per tick], 'final': state} for the expert on `seed`."""
    cfg = balance_config(spec)
    definition = spec['definition']
    world = StocksFlowsWorld.from_spec(spec, seed)
    rng = random.Random(f'expert:{seed}')
    path = []
    for _ in range(definition.get('ticks', 52)):
        path.append(world.step(_actions_for('expert', world, definition, cfg, rng)))
    return {'won': _won(cfg['win'], world.state), 'path': path, 'final': dict(world.state)}


def expert_win_rate(spec, rollouts=50, base_seed=1000):
    """Return {'win_rate', 'rollouts', 'meets_bar'} for the expert over seeds base_seed.."""
    if isinstance(rollouts, bool) or not isinstance(rollouts, int) or not 1 <= rollouts <= MAX_ROLLOUTS:
        raise WorldConfigError(f'rollouts must be a whole number from 1 to {MAX_ROLLOUTS}')
    wins = sum(rollout(spec, 'expert', base_seed + i)['won'] for i in range(rollouts))
    rate = round(wins / rollouts, 4)
    return {'win_rate': rate, 'rollouts': rollouts, 'meets_bar': rate >= WIN_BAR}
