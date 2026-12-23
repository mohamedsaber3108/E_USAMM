"""Kind `resource_allocation` (P25-F2): split a budget across competing priorities.

spec = {'kind': 'resource_allocation',
        'params': {'budget': 1..10000 (100)},                          a whole number
        'categories': {id: {'min': whole >= 0, 'max': whole > min, 'weight': >0..100}}}   2 to 8

Action: {'allocations': {category id: whole number}} with every category named. Each amount
must be from the category's min to its max, and the total must not pass the budget. One valid
action ends the run.

Each category has diminishing returns: with x = (amount - min) / (max - min), its value is
weight * (1 - (1 - x)^2). The first units buy the most. The score is the learner's total value
as a share of the best possible total (found by a greedy fill of the highest marginal gain,
which is exact for these concave curves), 0..100.
"""
from ..core.world import WorldConfigError
from ._common import check_params, clean_actions, num, public_state

KIND = 'resource_allocation'
_BOUNDS = {'budget': (1, 10000)}
_MAX_CATEGORIES = 8


def _whole(x):
    return num(x) and x == int(x)


def validate_spec(spec):
    errors = check_params(spec.get('params', {}), _BOUNDS, {})
    cats = spec.get('categories')
    if not isinstance(cats, dict) or not 2 <= len(cats) <= _MAX_CATEGORIES:
        return errors + [f'categories must be an object with 2 to {_MAX_CATEGORIES} entries']
    budget = spec.get('params', {}).get('budget', 100)
    floor = 0
    for cid, c in cats.items():
        label = f'categories.{str(cid)[:50]}'
        if not isinstance(cid, str) or not isinstance(c, dict) or set(c) != {'min', 'max', 'weight'}:
            errors.append(f'{label} needs a text id and keys min, max, weight')
            continue
        if not (_whole(c['min']) and _whole(c['max']) and 0 <= c['min'] < c['max']):
            errors.append(f'{label} needs whole numbers with 0 <= min < max')
            continue
        if not (num(c['weight']) and 0 < c['weight'] <= 100):
            errors.append(f'{label}.weight must be a number above 0, up to 100')
        floor += c['min']
    if not errors and num(budget) and floor > budget:
        errors.append('the minimums add up to more than the budget')
    return errors


def _value(c, amount):
    x = (amount - c['min']) / (c['max'] - c['min'])
    return c['weight'] * (1 - (1 - x) ** 2)


class ResourceAllocationWorld:
    KIND = KIND

    def __init__(self, spec, seed, session_id=None):
        errors = validate_spec(spec)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.budget = int(spec.get('params', {}).get('budget', 100))
        self.cats = {k: {'min': int(c['min']), 'max': int(c['max']), 'weight': float(c['weight'])}
                     for k, c in spec['categories'].items()}
        self.seed, self.session_id = seed, session_id  # the model is deterministic; the seed is kept for the record
        self.allocations = None
        self.tick = 0
        self.finished = False
        self._best = None

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec, seed, session_id=session_id)

    @property
    def done(self):
        return self.finished

    def total_value(self, allocations):
        return sum(_value(self.cats[k], a) for k, a in allocations.items())

    def best_allocation(self):
        """The allocation with the highest total value (greedy on the marginal gain; exact for concave curves)."""
        if self._best is None:
            alloc = {k: c['min'] for k, c in self.cats.items()}
            left = self.budget - sum(alloc.values())
            while left > 0:
                gains = {k: _value(c, alloc[k] + 1) - _value(c, alloc[k])
                         for k, c in self.cats.items() if alloc[k] < c['max']}
                if not gains:
                    break
                alloc[max(sorted(gains), key=lambda k: gains[k])] += 1
                left -= 1
            self._best = alloc
        return dict(self._best)

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        given = clean_actions(actions).get('allocations')
        if not isinstance(given, dict) or set(given) != set(self.cats):
            raise WorldConfigError('allocations must name every category')
        for k, a in given.items():
            c = self.cats[k]
            if not (_whole(a) and c['min'] <= a <= c['max']):
                raise WorldConfigError(f'{k} must be a whole number from {c["min"]} to {c["max"]}')
        if sum(given.values()) > self.budget:
            raise WorldConfigError(f'the total is over the budget of {self.budget}')
        self.allocations = {k: int(a) for k, a in given.items()}
        self.tick += 1
        self.finished = True
        return public_state(self.snapshot_state())

    def score(self):
        if self.allocations is None:
            return 0.0
        best = self.total_value(self.best_allocation())
        return round(max(0.0, min(100.0, 100.0 * self.total_value(self.allocations) / best)), 4)

    def snapshot_state(self):
        snap = {'tick': self.tick, 'budget': self.budget, 'finished': self.finished,
                '_engine': {'allocations': self.allocations}}
        if self.finished:
            snap.update(allocations=dict(self.allocations), score=self.score(),
                        best_allocation=self.best_allocation(), spent=sum(self.allocations.values()))
        return snap

    def restore_state(self, snap):
        self.tick, self.finished = snap['tick'], snap['finished']
        alloc = snap['_engine']['allocations']
        self.allocations = None if alloc is None else {k: int(v) for k, v in alloc.items()}
