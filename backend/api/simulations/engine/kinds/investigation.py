"""Kind `investigation` (P25-A1): find the cause with a limited budget.

spec = {'kind': 'investigation',
        'params': {'budget': 1..100},
        'hypotheses': [id, ...]            2 to 10 ids
        'truth': id                         optional; if missing the seed picks one (stream 'truth')
        'clues': {id: {'indicates': hypothesis id, 'reliability': 0.5..1, 'cost': 1..20}}}

Action: {'inspect': clue_id} or {'conclude': hypothesis_id}.
Inspecting a clue gives a signal. If the truth is the clue's hypothesis the signal is
positive with probability = reliability, otherwise it is positive with probability
1 - reliability (stream 'signal'). Beliefs start equal and are updated by Bayes' rule,
so the posterior always sums to 1. Each clue can be inspected once. The LLM may
describe a signal; the numbers all come from this model.
Score 0..100: 70 for the right conclusion, up to 30 for budget left, 0 if wrong or
not concluded.
"""
import math

from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import clean_actions, dump_rng, load_rng, public_state

KIND = 'investigation'
_MAX_HYP = 10
_MAX_CLUES = 30


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def validate_spec(spec):
    errors = []
    params = spec.get('params', {})
    if not isinstance(params, dict) or set(params) - {'budget'}:
        errors.append('params may only have budget')
        params = {}
    if 'budget' in params and not (_num(params['budget']) and 1 <= params['budget'] <= 100):
        errors.append('budget must be a number from 1 to 100')
    hyp = spec.get('hypotheses')
    if (not isinstance(hyp, list) or not 2 <= len(hyp) <= _MAX_HYP
            or any(not isinstance(h, str) for h in hyp) or len(set(hyp)) != len(hyp)):
        return errors + [f'hypotheses must be 2 to {_MAX_HYP} different text ids']
    if 'truth' in spec and spec['truth'] not in hyp:
        errors.append('truth must be one of the hypotheses')
    clues = spec.get('clues')
    if not isinstance(clues, dict) or not 1 <= len(clues) <= _MAX_CLUES:
        return errors + [f'clues must be an object with 1 to {_MAX_CLUES} entries']
    for cid, c in clues.items():
        label = f'clues.{str(cid)[:50]}'
        if not isinstance(cid, str) or not isinstance(c, dict) or set(c) != {'indicates', 'reliability', 'cost'}:
            errors.append(f'{label} needs keys indicates, reliability, cost')
            continue
        if c['indicates'] not in hyp:
            errors.append(f'{label}.indicates must be one of the hypotheses')
        if not (_num(c['reliability']) and 0.5 <= c['reliability'] <= 1):
            errors.append(f'{label}.reliability must be a number from 0.5 to 1')
        if not (_num(c['cost']) and 1 <= c['cost'] <= 20):
            errors.append(f'{label}.cost must be a number from 1 to 20')
    return errors


class InvestigationWorld:
    def __init__(self, spec, seed, session_id=None):
        errors = validate_spec(spec)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.hyp = list(spec['hypotheses'])
        self.clues = {k: dict(v) for k, v in sorted(spec['clues'].items())}
        self.budget = float(spec.get('params', {}).get('budget', 20))
        self.rng = RngStreams(seed, session_id=session_id)
        self.truth = spec.get('truth') or self.hyp[int(self.rng.stream('truth').random() * len(self.hyp))]
        self.belief = {h: 1.0 / len(self.hyp) for h in self.hyp}
        self.spent = 0.0
        self.tick = 0
        self.inspected = {}  # clue id -> True if the signal was positive
        self.conclusion = None

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec, seed, session_id=session_id)

    @property
    def done(self):
        return self.conclusion is not None

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        a = clean_actions(actions)
        if 'conclude' in a:
            if not isinstance(a['conclude'], str) or a['conclude'] not in self.belief:
                raise WorldConfigError('unknown hypothesis')
            self.tick += 1
            self.conclusion = a['conclude']
            return public_state(self.snapshot_state())
        cid = a.get('inspect')
        if not isinstance(cid, str) or cid not in self.clues or cid in self.inspected:
            raise WorldConfigError('inspect needs a known clue not yet inspected')
        clue = self.clues[cid]
        if self.spent + clue['cost'] > self.budget:
            raise WorldConfigError('not enough budget')
        self.tick += 1
        self.spent += clue['cost']
        r = clue['reliability']
        p_pos = r if self.truth == clue['indicates'] else 1 - r
        positive = self.rng.stream('signal').random() < p_pos
        self.inspected[cid] = positive
        for h in self.hyp:
            p_h = r if h == clue['indicates'] else 1 - r
            self.belief[h] *= p_h if positive else 1 - p_h
        total = sum(self.belief.values())
        if total <= 0:  # r = 1 and a contradicting signal: fall back to equal beliefs
            self.belief = {h: 1.0 / len(self.hyp) for h in self.hyp}
        else:
            self.belief = {h: v / total for h, v in self.belief.items()}
        return {**public_state(self.snapshot_state()), 'signal': 'positive' if positive else 'negative'}

    def snapshot_state(self):
        """Plain JSON. The truth is not in it, so it can go to the learner."""
        return {'tick': self.tick, 'spent': self.spent, 'budget': self.budget,
                'belief': {h: round(v, 6) for h, v in self.belief.items()},
                'inspected': sorted(self.inspected), 'conclusion': self.conclusion,
                '_engine': {'belief': dict(self.belief), 'signals': dict(self.inspected),
                            'rng': dump_rng(self.rng, ('signal',))}}

    def restore_state(self, snap):
        """Put a world built from the same spec and seed back to a snapshot_state() result.

        The truth is not stored: the same spec and seed give the same truth.
        """
        extra = snap['_engine']
        self.tick, self.spent, self.conclusion = snap['tick'], snap['spent'], snap['conclusion']
        self.belief = dict(extra['belief'])
        self.inspected = dict(extra['signals'])
        load_rng(self.rng, extra['rng'])

    def score(self):
        if self.conclusion != self.truth:
            return 0.0
        return round(70.0 + 30.0 * (1 - self.spent / self.budget), 4)
