"""Kind `negotiation` (P25-F3): bargain with a computer counterparty over several issues.

spec = {'kind': 'negotiation',
        'params': {'max_rounds': 1..20 (8), 'discount': 0..0.2 (0.03), 'noise': 0..0.2 (0.03),
                   'open': 0.5..1 (0.9), 'concession': 0.01..0.5 (0.1),
                   'reserve': 0.05..0.9 (0.35), 'batna': 0..1 (0.3)},
        'issues': {id: {'min': number, 'max': number > min, 'mine': >0..100, 'theirs': >0..100}}}   1 to 6

The learner wants the high end of every issue, the counterparty the low end. `mine` and `theirs`
are how much each side cares about the issue, so a good deal gives each side the issues it cares
about most. `theirs`, `open`, `concession`, `reserve` and `noise` are hidden from the learner.

The counterparty opens with its best offer (the low end everywhere). Its wish level starts at
`open` and drops by `concession` after each learner offer, never below `reserve`, plus a small
seeded wobble (stream 'counterparty'). It accepts an offer that gives it at least that much
of its own value. Otherwise it answers with a counter-offer that moves the learner's offer
toward its own side, just enough to reach its wish level.

Actions: {'action': 'offer', 'offer': {issue: number}} (every issue, inside its range),
{'action': 'accept'} (take the standing counter-offer) or {'action': 'walk'}.
The run ends on a deal, a walk-away, or when the learner has made `max_rounds` offers.
Score 0..100: on a deal, the learner's value of the deal, cut by `discount` for each round used.
A walk or a failed negotiation scores `batna` (the value of the best alternative) times 100.
"""
from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import check_params, clamp, clean_actions, dump_rng, load_rng, num, public_state

KIND = 'negotiation'
_BOUNDS = {'max_rounds': (1, 20), 'discount': (0, 0.2), 'noise': (0, 0.2), 'open': (0.5, 1),
           'concession': (0.01, 0.5), 'reserve': (0.05, 0.9), 'batna': (0, 1)}
_DEFAULTS = {'max_rounds': 8, 'discount': 0.03, 'noise': 0.03, 'open': 0.9, 'concession': 0.1,
             'reserve': 0.35, 'batna': 0.3}
_MAX_ISSUES = 6
_STREAMS = ('counterparty',)
_EPS = 0.005


def validate_spec(spec):
    errors = check_params(spec.get('params', {}), _BOUNDS, {})
    issues = spec.get('issues')
    if not isinstance(issues, dict) or not 1 <= len(issues) <= _MAX_ISSUES:
        return errors + [f'issues must be an object with 1 to {_MAX_ISSUES} entries']
    for iid, i in issues.items():
        label = f'issues.{str(iid)[:50]}'
        if not isinstance(iid, str) or not isinstance(i, dict) or set(i) != {'min', 'max', 'mine', 'theirs'}:
            errors.append(f'{label} needs a text id and keys min, max, mine, theirs')
            continue
        if not (num(i['min']) and num(i['max']) and i['min'] < i['max']):
            errors.append(f'{label} needs numbers with min < max')
        for k in ('mine', 'theirs'):
            if not (num(i[k]) and 0 < i[k] <= 100):
                errors.append(f'{label}.{k} must be a number above 0, up to 100')
    p = {**_DEFAULTS, **spec.get('params', {})}
    if not errors and p['open'] <= p['reserve']:
        errors.append('open must be higher than reserve')
    return errors


class NegotiationWorld:
    KIND = KIND

    def __init__(self, spec, seed, session_id=None):
        errors = validate_spec(spec)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.p = {**_DEFAULTS, **spec.get('params', {})}
        self.issues = {k: {f: float(v) for f, v in i.items()} for k, i in spec['issues'].items()}
        self.w_me = self._shares('mine')
        self.w_cp = self._shares('theirs')
        self.rng = RngStreams(seed, session_id=session_id)
        self.round = 0  # learner offers made so far
        self.tick = 0
        self.standing = self._values({k: 0.0 for k in self.issues})  # the counterparty opens at its best
        self.history = []  # [{'by': 'you'|'them', 'offer': {...}}]
        self.outcome = None  # 'deal', 'walk' or 'timeout'
        self.agreement = None
        self._final = None

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec, seed, session_id=session_id)

    def _shares(self, key):
        total = sum(i[key] for i in self.issues.values())
        return {k: i[key] / total for k, i in self.issues.items()}

    def _norm(self, offer):
        return {k: (offer[k] - i['min']) / (i['max'] - i['min']) for k, i in self.issues.items()}

    def _values(self, x):
        return {k: round(i['min'] + x[k] * (i['max'] - i['min']), 2) for k, i in self.issues.items()}

    def my_utility(self, offer):
        x = self._norm(offer)
        return sum(self.w_me[k] * x[k] for k in x)

    def their_utility(self, offer):
        x = self._norm(offer)
        return 1 - sum(self.w_cp[k] * x[k] for k in x)

    def wish(self, r):
        """The counterparty's wish level at learner offer number r (0 based), before the wobble."""
        return max(self.p['reserve'], self.p['open'] - self.p['concession'] * r)

    def best_offer(self, target):
        """The offer with the highest value for the learner that still gives the counterparty `target`.

        Fractional fill: give ground first on the issues that cost the learner least per point the
        counterparty gains. Returns {issue: value} or None when the target cannot be reached.
        """
        if target > 1:
            return None
        x = {k: 1.0 for k in self.issues}
        need = target  # the counterparty's utility is 0 when every x is 1
        for k in sorted(self.issues, key=lambda k: (self.w_me[k] / self.w_cp[k], k)):
            if need <= 0:
                break
            give = min(1.0, need / self.w_cp[k])
            x[k] -= give
            need -= give * self.w_cp[k]
        return self._values(x)

    @property
    def done(self):
        return self.outcome is not None

    def _discount(self):
        return max(0.0, 1 - self.p['discount'] * self.round)

    def _close(self, outcome, agreement=None):
        self.outcome, self.agreement = outcome, agreement
        if outcome == 'deal':
            self._final = 100.0 * self.my_utility(agreement) * self._discount()
        else:
            self._final = 100.0 * self.p['batna']

    def _read_offer(self, raw):
        if not isinstance(raw, dict) or set(raw) != set(self.issues):
            raise WorldConfigError('offer must name every issue')
        for k, v in raw.items():
            i = self.issues[k]
            if not (num(v) and i['min'] <= v <= i['max']):
                raise WorldConfigError(f'{k} must be a number from {i["min"]:g} to {i["max"]:g}')
        return {k: float(v) for k, v in raw.items()}

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        a = clean_actions(actions)
        kind = a.get('action')
        if kind not in ('offer', 'accept', 'walk'):
            raise WorldConfigError('action must be offer, accept or walk')
        offer = self._read_offer(a.get('offer')) if kind == 'offer' else None
        self.tick += 1
        if kind == 'walk':
            self._close('walk')
        elif kind == 'accept':
            self._close('deal', self.standing)
        else:
            self.history.append({'by': 'you', 'offer': offer})
            wobble = self.rng.stream('counterparty').uniform(-self.p['noise'], self.p['noise'])
            if self.their_utility(offer) >= max(self.p['reserve'], self.wish(self.round) + wobble):
                self._close('deal', offer)
            elif self.round + 1 >= self.p['max_rounds']:
                self.round += 1
                self._close('timeout')
            else:
                x = self._norm(offer)
                gain = sum(self.w_cp[k] * x[k] for k in x)  # what the counterparty gives up by taking the offer
                f = min(1.0, (1 - self.wish(self.round)) / gain) if gain > 0 else 1.0
                self.round += 1
                self.standing = self._values({k: x[k] * f for k in x})
                self.history.append({'by': 'them', 'offer': dict(self.standing)})
        return public_state(self.snapshot_state())

    def score(self):
        return round(clamp(self._final or 0.0, 0.0, 100.0), 4)

    def snapshot_state(self):
        snap = {'tick': self.tick, 'round': self.round, 'rounds_total': self.p['max_rounds'],
                'standing': dict(self.standing), 'standing_value': round(100 * self.my_utility(self.standing)),
                'history': list(self.history), 'finished': self.done, 'outcome': self.outcome,
                '_engine': {'rng': dump_rng(self.rng, _STREAMS), 'final': self._final}}
        if self.done:
            snap.update(agreement=self.agreement, score=self.score())
        return snap

    def restore_state(self, snap):
        self.tick, self.round = snap['tick'], snap['round']
        self.standing, self.history = dict(snap['standing']), list(snap['history'])
        self.outcome = snap['outcome']
        self.agreement = snap.get('agreement')
        self._final = snap['_engine']['final']
        load_rng(self.rng, snap['_engine']['rng'])
