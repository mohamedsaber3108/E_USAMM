"""Kind `stakeholder_roleplay` (P25-A1): win people over, one turn at a time.

spec = {'kind': 'stakeholder_roleplay', 'params': {'max_turns': 1..30, 'goal': 0..100},
        'stakeholders': {id: {'style': style, 'trust': 0..100, 'weight': >0}}}
Styles: analytical, relational, dominant. 1 to 10 stakeholders.

Action per turn: {'stakeholder': id, 'approach': 'listen'|'inform'|'negotiate'|'pressure'}.
The change in trust is a fixed table (style x approach) plus a small seeded jitter
(stream 'reaction'). Trust stays in 0..100. Pressing the same person twice in a row
costs extra trust. The model returns a reaction code (warmer, same, cooler); the LLM
may turn that code into words, and it never sets a number.
Score 0..100: weighted mean trust, minus 5 points per pressure turn, floor 0.
"""
import math

from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import clean_actions, dump_rng, load_rng, public_state

KIND = 'stakeholder_roleplay'
APPROACHES = ('listen', 'inform', 'negotiate', 'pressure')
# trust change per approach, by style
_EFFECT = {
    'analytical': {'listen': 2, 'inform': 8, 'negotiate': 4, 'pressure': -8},
    'relational': {'listen': 8, 'inform': 2, 'negotiate': 4, 'pressure': -10},
    'dominant': {'listen': 1, 'inform': 3, 'negotiate': 7, 'pressure': -3},
}
_JITTER = 2.0
_PRESSURE_REPEAT = -5
_PRESSURE_SCORE_COST = 5.0
_MAX_STAKEHOLDERS = 10


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def validate_spec(spec):
    errors = []
    params = spec.get('params', {})
    if not isinstance(params, dict) or set(params) - {'max_turns', 'goal'}:
        errors.append('params may only have max_turns and goal')
        params = {}
    if 'max_turns' in params and not (_num(params['max_turns']) and 1 <= params['max_turns'] <= 30):
        errors.append('max_turns must be a number from 1 to 30')
    elif 'max_turns' in params and params['max_turns'] != int(params['max_turns']):
        errors.append('max_turns must be a whole number')
    if 'goal' in params and not (_num(params['goal']) and 0 <= params['goal'] <= 100):
        errors.append('goal must be a number from 0 to 100')
    sh = spec.get('stakeholders')
    if not isinstance(sh, dict) or not 1 <= len(sh) <= _MAX_STAKEHOLDERS:
        return errors + [f'stakeholders must be an object with 1 to {_MAX_STAKEHOLDERS} entries']
    for sid, s in sh.items():
        label = f'stakeholders.{str(sid)[:50]}'
        if not isinstance(sid, str) or not isinstance(s, dict) or set(s) - {'style', 'trust', 'weight'}:
            errors.append(f'{label} needs a text id and keys style, trust, weight')
            continue
        if s.get('style') not in _EFFECT:
            errors.append(f'{label}.style must be one of {sorted(_EFFECT)}')
        if not (_num(s.get('trust', 30)) and 0 <= s.get('trust', 30) <= 100):
            errors.append(f'{label}.trust must be a number from 0 to 100')
        if not (_num(s.get('weight', 1)) and 0 < s.get('weight', 1) <= 100):
            errors.append(f'{label}.weight must be a number above 0, up to 100')
    return errors


class StakeholderWorld:
    def __init__(self, spec, seed, session_id=None):
        errors = validate_spec(spec)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        params = spec.get('params', {})
        self.max_turns = int(params.get('max_turns', 10))
        self.goal = float(params.get('goal', 60))
        self.styles = {k: s['style'] for k, s in spec['stakeholders'].items()}
        self.weights = {k: float(s.get('weight', 1)) for k, s in spec['stakeholders'].items()}
        self.trust = {k: float(s.get('trust', 30)) for k, s in spec['stakeholders'].items()}
        self.rng = RngStreams(seed, session_id=session_id)
        self.tick = 0
        self.pressure_turns = 0
        self.last = None  # (stakeholder, approach) of the previous turn
        self.log = []

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec, seed, session_id=session_id)

    @property
    def done(self):
        return self.tick >= self.max_turns

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        a = clean_actions(actions)
        who, how = a.get('stakeholder'), a.get('approach')
        if not isinstance(who, str) or who not in self.trust or how not in APPROACHES:
            raise WorldConfigError('action needs a known stakeholder and approach')
        self.tick += 1
        # the draw happens on every valid turn, so the stream position depends only on the turn count
        jitter = self.rng.stream('reaction').uniform(-_JITTER, _JITTER)
        delta = _EFFECT[self.styles[who]][how] + jitter
        if how == 'pressure':
            self.pressure_turns += 1
            if self.last == (who, 'pressure'):
                delta += _PRESSURE_REPEAT
        self.trust[who] = max(0.0, min(100.0, self.trust[who] + delta))
        self.last = (who, how)
        reaction = 'warmer' if delta > 1 else 'cooler' if delta < -1 else 'same'
        self.log.append({'tick': self.tick, 'stakeholder': who, 'approach': how, 'reaction': reaction})
        return {**public_state(self.snapshot_state()), 'reaction': reaction}

    def snapshot_state(self):
        """Plain JSON of the state. '_engine' holds what restore_state needs (exact trust, log, RNG)."""
        return {'tick': self.tick, 'trust': {k: round(v, 4) for k, v in self.trust.items()},
                'pressure_turns': self.pressure_turns,
                '_engine': {'trust': dict(self.trust), 'last': list(self.last) if self.last else None,
                            'log': [dict(e) for e in self.log], 'rng': dump_rng(self.rng, ('reaction',))}}

    def restore_state(self, snap):
        """Put a world built from the same spec and seed back to a snapshot_state() result."""
        extra = snap['_engine']
        self.tick, self.pressure_turns = snap['tick'], snap['pressure_turns']
        self.trust = dict(extra['trust'])
        self.last = tuple(extra['last']) if extra['last'] else None
        self.log = [dict(e) for e in extra['log']]
        load_rng(self.rng, extra['rng'])

    def mean_trust(self):
        total = sum(self.weights.values())
        return sum(self.trust[k] * w for k, w in self.weights.items()) / total

    def won(self):
        return self.mean_trust() >= self.goal

    def score(self):
        s = self.mean_trust() - _PRESSURE_SCORE_COST * self.pressure_turns
        return round(max(0.0, min(100.0, s)), 4)
