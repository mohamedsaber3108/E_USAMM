"""Kind `agent_market` (P25-A1): many simple buyers, word of mouth, one seller.

An agent-based model written in-house (no Mesa import). Each buyer has a willingness to pay
(drawn once, stream 'init') and may adopt the product. Adopters tell others.

spec = {'kind': 'agent_market', 'params': {...}} with these keys (all bounded):
  agents 10..500 (200)   contacts 1..10 (3)   base_adopt 0..1 (0.01)   wom_strength 0..1 (0.15)
  churn 0..1 (0.02)      wtp_min 0..1000 (20)  wtp_max 0..1000 (100), at least wtp_min
  start_price 0..1000 (50)  unit_cost 0..1000 (10)  ad_cap 0..10000 (500)
  profit_target 1..1e9 (10000)  max_ticks 1..100 (30)

Action per tick: {'price': p, 'ad_spend': a}. price is clamped to 0..1000 and ad_spend to
0..ad_cap. A missing or non-number field keeps the last value.
Each tick (all buyers decide from the state at the start of the tick):
 - a non-adopter whose willingness to pay is at least the price adopts with probability
   base_adopt + 0.1 * (1 - exp(-ad_spend / 100)) + wom_strength * (share of adopters among
   `contacts` random buyers), capped at 1;
 - an adopter leaves with probability `churn`.
The random draws per buyer are the same in number every tick (stream 'contacts'), so the
stream position depends only on the tick count.
Profit per tick = adopters * (price - unit_cost) - ad_spend. Score 0..100: 100 * cumulative
profit / profit_target, clamped.
"""
import math

from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import check_params, clamp, clean_actions, dump_rng, load_rng, num, public_state

KIND = 'agent_market'
_BOUNDS = {
    'agents': (10, 500), 'contacts': (1, 10), 'base_adopt': (0, 1), 'wom_strength': (0, 1),
    'churn': (0, 1), 'wtp_min': (0, 1000), 'wtp_max': (0, 1000), 'start_price': (0, 1000),
    'unit_cost': (0, 1000), 'ad_cap': (0, 10000), 'profit_target': (1, 1e9), 'max_ticks': (1, 100),
}
_DEFAULTS = {
    'agents': 200, 'contacts': 3, 'base_adopt': 0.01, 'wom_strength': 0.15, 'churn': 0.02,
    'wtp_min': 20, 'wtp_max': 100, 'start_price': 50, 'unit_cost': 10, 'ad_cap': 500,
    'profit_target': 10000, 'max_ticks': 30,
}
_STREAMS = ('init', 'contacts')
_AD_SCALE = 100.0
_AD_EFFECT = 0.1


def validate_params(params):
    errors = check_params(params, _BOUNDS, _DEFAULTS)
    if not errors:
        p = {**_DEFAULTS, **params}
        if p['wtp_min'] > p['wtp_max']:
            errors.append('wtp_min must not be more than wtp_max')
    return errors


class AgentMarketWorld:
    def __init__(self, params, seed, session_id=None):
        errors = validate_params(params)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.p = {**_DEFAULTS, **params}
        self.n = int(self.p['agents'])
        self.rng = RngStreams(seed, session_id=session_id)
        init = self.rng.stream('init')
        self.wtp = [init.uniform(self.p['wtp_min'], self.p['wtp_max']) for _ in range(self.n)]
        self.adopted = [False] * self.n
        self.tick = 0
        self.price = float(self.p['start_price'])
        self.ad = 0.0
        self.profit = 0.0

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec.get('params', {}), seed, session_id=session_id)

    @property
    def done(self):
        return self.tick >= self.p['max_ticks']

    @property
    def adopters(self):
        return sum(self.adopted)

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        a = clean_actions(actions)
        if num(a.get('price')):
            self.price = clamp(float(a['price']), 0.0, 1000.0)
        if num(a.get('ad_spend')):
            self.ad = clamp(float(a['ad_spend']), 0.0, float(self.p['ad_cap']))
        self.tick += 1
        rng = self.rng.stream('contacts')
        k, p = int(self.p['contacts']), self.p
        ad_push = _AD_EFFECT * (1 - math.exp(-self.ad / _AD_SCALE))
        before = self.adopted
        after = list(before)
        for i in range(self.n):
            seen = sum(before[rng.randrange(self.n)] for _ in range(k))
            roll = rng.random()
            if before[i]:
                after[i] = roll >= p['churn']
            elif self.wtp[i] >= self.price:
                prob = min(1.0, p['base_adopt'] + ad_push + p['wom_strength'] * seen / k)
                after[i] = roll < prob
        self.adopted = after
        self.profit += self.adopters * (self.price - p['unit_cost']) - self.ad
        return public_state(self.snapshot_state())

    def snapshot_state(self):
        """Plain JSON. The buyers' willingness to pay is not in it: the same spec and seed give it back."""
        return {'tick': self.tick, 'adopters': self.adopters, 'share': round(self.adopters / self.n, 4),
                'price': self.price, 'ad_spend': self.ad, 'profit': round(self.profit, 4),
                '_engine': {'adopted': [int(x) for x in self.adopted], 'profit': self.profit,
                            'rng': dump_rng(self.rng, _STREAMS)}}

    def restore_state(self, snap):
        extra = snap['_engine']
        self.tick, self.price, self.ad = snap['tick'], snap['price'], snap['ad_spend']
        self.adopted = [bool(x) for x in extra['adopted']]
        self.profit = extra['profit']
        load_rng(self.rng, extra['rng'])

    def score(self):
        return round(clamp(100.0 * self.profit / self.p['profit_target'], 0.0, 100.0), 4)
