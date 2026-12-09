"""Kind `competitive_rounds` (P25-A1): firms x segments x rounds with a shared market.

Original model, Capsim-style in spirit only. The learner runs firm 'you'. The other firms
follow a fixed policy, so the run is deterministic.

spec = {'kind': 'competitive_rounds',
        'params': {'rounds': 1..20 (8), 'unit_cost': 0..1000 (10), 'ref_price': 1..1000 (50),
                   'marketing_cap': 0..100000 (1000), 'quality_cap': 0..100 (30),
                   'market_noise': 0..0.3 (0.05)},
        'firms': {id: policy}      1 to 5 rivals; policy is aggressive, premium, follower or fixed
        'segments': {id: {'size': 1..1000000, 'price_sensitivity': 0..5, 'quality_sensitivity': 0..5}}}
        1 to 6 segments

Action per round: {'price': p, 'marketing': m, 'quality': q}. price is clamped to
unit_cost..10*ref_price (and at least 0), marketing to 0..marketing_cap, quality spend to
0..quality_cap. A missing or non-number field keeps the last value (price starts at ref_price,
the others at 0). Quality of a firm starts at 30 and grows with spend, with diminishing
returns, up to 100.
Each segment splits its demand between firms by a softmax of
  -price_sensitivity * price / ref_price + quality_sensitivity * quality / 50 + 0.3 * ln(1 + marketing / 100)
Segment demand = size * (1 + shared noise, stream 'market'). Profit = units * (price - unit_cost)
- marketing - quality spend. Score 0..100: the learner's share of all positive cumulative profit.
"""
import math

from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import check_params, clamp, clean_actions, dump_rng, load_rng, num, public_state

KIND = 'competitive_rounds'
YOU = 'you'
POLICIES = ('aggressive', 'premium', 'follower', 'fixed')
_BOUNDS = {'rounds': (1, 20), 'unit_cost': (0, 1000), 'ref_price': (1, 1000),
           'marketing_cap': (0, 100000), 'quality_cap': (0, 100), 'market_noise': (0, 0.3)}
_DEFAULTS = {'rounds': 8, 'unit_cost': 10, 'ref_price': 50, 'marketing_cap': 1000,
             'quality_cap': 30, 'market_noise': 0.05}
_START_QUALITY = 30.0
_MAX_FIRMS, _MAX_SEGMENTS = 5, 6
_STREAMS = ('market',)


def validate_spec(spec):
    errors = check_params(spec.get('params', {}), _BOUNDS, _DEFAULTS)
    firms = spec.get('firms')
    if not isinstance(firms, dict) or not 1 <= len(firms) <= _MAX_FIRMS:
        errors.append(f'firms must be an object with 1 to {_MAX_FIRMS} rivals')
    else:
        for fid, pol in firms.items():
            if not isinstance(fid, str) or fid == YOU or pol not in POLICIES:
                errors.append(f'firms.{str(fid)[:50]} needs a text id (not "you") and a policy from {list(POLICIES)}')
    segs = spec.get('segments')
    if not isinstance(segs, dict) or not 1 <= len(segs) <= _MAX_SEGMENTS:
        return errors + [f'segments must be an object with 1 to {_MAX_SEGMENTS} entries']
    for sid, s in segs.items():
        label = f'segments.{str(sid)[:50]}'
        if not isinstance(sid, str) or not isinstance(s, dict) or set(s) != {'size', 'price_sensitivity', 'quality_sensitivity'}:
            errors.append(f'{label} needs a text id and keys size, price_sensitivity, quality_sensitivity')
            continue
        for key, lo, hi in (('size', 1, 1000000), ('price_sensitivity', 0, 5), ('quality_sensitivity', 0, 5)):
            if not (num(s[key]) and lo <= s[key] <= hi):
                errors.append(f'{label}.{key} must be a number from {lo} to {hi}')
    return errors


class CompetitiveWorld:
    def __init__(self, spec, seed, session_id=None):
        errors = validate_spec(spec)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.p = {**_DEFAULTS, **spec.get('params', {})}
        self.policies = dict(sorted(spec['firms'].items()))
        self.segments = {k: dict(v) for k, v in sorted(spec['segments'].items())}
        self.ids = [YOU] + list(self.policies)
        self.rng = RngStreams(seed, session_id=session_id)
        self.tick = 0
        self.quality = {f: _START_QUALITY for f in self.ids}
        self.last_price = {f: float(self.p['ref_price']) for f in self.ids}
        self.last = {'marketing': 0.0, 'quality': 0.0}  # the learner's last choices
        self.profit = {f: 0.0 for f in self.ids}
        self.units = {f: 0.0 for f in self.ids}

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec, seed, session_id=session_id)

    @property
    def done(self):
        return self.tick >= self.p['rounds']

    def _rival(self, policy):
        ref, mcap, qcap = self.p['ref_price'], self.p['marketing_cap'], self.p['quality_cap']
        if policy == 'aggressive':
            return 0.8 * ref, 0.5 * mcap, 0.3 * qcap
        if policy == 'premium':
            return 1.3 * ref, 0.2 * mcap, qcap
        if policy == 'follower':
            others = [self.last_price[f] for f in self.ids if f != YOU]
            return sum(others) / len(others), 0.3 * mcap, 0.3 * qcap
        return float(ref), 0.2 * mcap, 0.0

    def _choices(self, actions):
        a = clean_actions(actions)
        p = self.p
        mine = {'price': self.last_price[YOU], **self.last}
        for key in ('price', 'marketing', 'quality'):
            if num(a.get(key)):
                mine[key] = float(a[key])
        out = {YOU: (clamp(mine['price'], p['unit_cost'], 10.0 * p['ref_price']),
                     clamp(mine['marketing'], 0.0, p['marketing_cap']),
                     clamp(mine['quality'], 0.0, p['quality_cap']))}
        for fid, pol in self.policies.items():
            price, mkt, qual = self._rival(pol)
            out[fid] = (clamp(price, p['unit_cost'], 10.0 * p['ref_price']), mkt, qual)
        return out

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        choice = self._choices(actions)
        self.tick += 1
        for f, (_price, _mkt, spend) in choice.items():  # quality builds up with diminishing returns
            self.quality[f] = min(100.0, self.quality[f] + 0.2 * spend * (1 - self.quality[f] / 100.0))
        noise = self.p['market_noise']
        units = {f: 0.0 for f in self.ids}
        for seg in self.segments.values():
            demand = seg['size'] * (1 + self.rng.stream('market').uniform(-noise, noise))
            util = {f: -seg['price_sensitivity'] * choice[f][0] / self.p['ref_price']
                       + seg['quality_sensitivity'] * self.quality[f] / 50.0
                       + 0.3 * math.log1p(choice[f][1] / 100.0) for f in self.ids}
            top = max(util.values())
            weights = {f: math.exp(u - top) for f, u in util.items()}
            total = sum(weights.values())
            for f in self.ids:
                units[f] += demand * weights[f] / total
        for f in self.ids:
            price, mkt, spend = choice[f]
            self.units[f] += units[f]
            self.profit[f] += units[f] * (price - self.p['unit_cost']) - mkt - spend
            self.last_price[f] = price
        self.last = {'marketing': choice[YOU][1], 'quality': choice[YOU][2]}
        return public_state(self.snapshot_state())

    def snapshot_state(self):
        """Plain JSON. '_engine' holds the RNG positions and the learner's last choices."""
        return {'tick': self.tick, 'profit': {f: round(v, 4) for f, v in self.profit.items()},
                'units': {f: round(v, 4) for f, v in self.units.items()},
                'quality': {f: round(v, 4) for f, v in self.quality.items()},
                'price': dict(self.last_price),
                '_engine': {'profit': dict(self.profit), 'units': dict(self.units), 'quality': dict(self.quality),
                            'last': dict(self.last), 'rng': dump_rng(self.rng, _STREAMS)}}

    def restore_state(self, snap):
        extra = snap['_engine']
        self.tick = snap['tick']
        self.profit, self.units, self.quality = dict(extra['profit']), dict(extra['units']), dict(extra['quality'])
        self.last_price = dict(snap['price'])
        self.last = dict(extra['last'])
        load_rng(self.rng, extra['rng'])

    def leader(self):
        return max(self.ids, key=lambda f: (self.profit[f], f == YOU))

    def score(self):
        gains = {f: max(0.0, v) for f, v in self.profit.items()}
        total = sum(gains.values())
        return round(100.0 * gains[YOU] / total, 4) if total > 0 else 0.0
