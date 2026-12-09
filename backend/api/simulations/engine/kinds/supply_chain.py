"""Kind `supply_chain` (P25-A1): a multi-echelon chain in the style of the Beer Game.

Original model. Echelon 0 sells to customers, the last echelon (the factory) starts
production. Each echelon holds stock, may owe goods (backlog) and waits `lead_time`
ticks for goods it ordered. The learner sets the order of ONE echelon (`player`);
the others follow a fixed base-stock rule, so the run is deterministic.

spec = {'kind': 'supply_chain', 'params': {...}} with these keys (all bounded):
  echelons 2..6 (4)           player 0..5, below echelons (0)   lead_time 1..5 (2)
  start_inventory 0..1000 (12)  max_order 0..1000 (100)
  demand_base 0..100 (4)  demand_step 0..100 (8)  demand_step_tick 1..100 (5)
  demand_noise 0..10 (1)  (whole units, stream 'demand')
  holding_cost 0..100 (0.5)  backlog_cost 0..100 (1.0)  max_ticks 1..100 (30)

Action per tick: {'order': n}, clamped to 0..max_order. Without it the player orders
by the same base-stock rule as the others.
Score 0..100: 100 / (1 + chain cost / reference cost). The reference cost is, per echelon and
tick, the opening stock held plus a backlog of two ticks of peak demand. Lower stock and
backlog cost across the whole chain gives a higher score.
"""
from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import check_params, clamp, clean_actions, dump_rng, load_rng, num, public_state

KIND = 'supply_chain'
_BOUNDS = {
    'echelons': (2, 6), 'player': (0, 5), 'lead_time': (1, 5), 'start_inventory': (0, 1000),
    'max_order': (0, 1000), 'demand_base': (0, 100), 'demand_step': (0, 100),
    'demand_step_tick': (1, 100), 'demand_noise': (0, 10), 'holding_cost': (0, 100),
    'backlog_cost': (0, 100), 'max_ticks': (1, 100),
}
_DEFAULTS = {
    'echelons': 4, 'player': 0, 'lead_time': 2, 'start_inventory': 12, 'max_order': 100,
    'demand_base': 4, 'demand_step': 8, 'demand_step_tick': 5, 'demand_noise': 1,
    'holding_cost': 0.5, 'backlog_cost': 1.0, 'max_ticks': 30,
}
_STREAMS = ('demand',)


def validate_params(params):
    errors = check_params(params, _BOUNDS, _DEFAULTS)
    if not errors:
        p = {**_DEFAULTS, **params}
        if p['player'] >= p['echelons']:
            errors.append('player must be below echelons')
    return errors


class SupplyChainWorld:
    def __init__(self, params, seed, session_id=None):
        errors = validate_params(params)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.p = {**_DEFAULTS, **params}
        self.n = int(self.p['echelons'])
        self.player = int(self.p['player'])
        self.rng = RngStreams(seed, session_id=session_id)
        self.tick = 0
        base = int(self.p['demand_base'])
        self.inventory = [float(self.p['start_inventory'])] * self.n
        self.backlog = [0.0] * self.n
        self.pipeline = [[float(base)] * int(self.p['lead_time']) for _ in range(self.n)]
        self.incoming = [float(base)] * self.n  # orders each echelon must serve this tick
        self.cost = 0.0
        self.orders = []  # the player's order each tick
        self.demands = []

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec.get('params', {}), seed, session_id=session_id)

    @property
    def done(self):
        return self.tick >= self.p['max_ticks']

    def _demand(self):
        p = self.p
        mean = p['demand_base'] + (p['demand_step'] if self.tick >= p['demand_step_tick'] else 0)
        noise = round(self.rng.stream('demand').uniform(-p['demand_noise'], p['demand_noise']))
        return float(max(0, round(mean) + noise))

    def _rule_order(self, i):
        position = self.inventory[i] - self.backlog[i] + sum(self.pipeline[i])
        if i == self.n - 1:  # the factory's pipeline does not hold its own new order yet
            position += self.incoming[i]
        target = self.p['start_inventory'] + self.p['lead_time'] * self.incoming[i]
        return self.incoming[i] + (target - position) / (self.p['lead_time'] + 1)

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        want = clean_actions(actions).get('order')
        self.tick += 1
        self.incoming[0] = self._demand()
        self.demands.append(self.incoming[0])
        for i in range(self.n):  # goods that were ordered lead_time ticks ago arrive
            self.inventory[i] += self.pipeline[i].pop(0)
        for i in range(self.n):  # ship what is owed and what is asked
            owed = self.backlog[i] + self.incoming[i]
            ship = min(self.inventory[i], owed)
            self.inventory[i] -= ship
            self.backlog[i] = owed - ship
            if i > 0:
                self.pipeline[i - 1].append(ship)
        cap = float(self.p['max_order'])
        nxt = [0.0] * self.n
        for i in range(self.n):
            if i == self.player and num(want):
                order = want
            else:
                order = self._rule_order(i)
            order = float(round(clamp(order, 0.0, cap)))
            if i == self.player:
                self.orders.append(order)
            if i + 1 < self.n:
                nxt[i + 1] = order
            else:
                self.pipeline[i].append(order)  # the factory produces what it orders
        for i in range(1, self.n):
            self.incoming[i] = nxt[i]
        self.cost += sum(self.p['holding_cost'] * self.inventory[i] + self.p['backlog_cost'] * self.backlog[i]
                         for i in range(self.n))
        return public_state(self.snapshot_state())

    def _reference_cost(self):
        """Per echelon and tick: the opening stock held, plus a backlog of two ticks of peak demand."""
        p = self.p
        peak = max(1.0, p['demand_base'] + p['demand_step'])
        per = p['start_inventory'] * p['holding_cost'] + 2 * peak * p['backlog_cost']
        return max(1e-9, p['max_ticks'] * self.n * per)

    def bullwhip(self):
        """Spread of the player's orders divided by spread of customer demand (1 = no amplification)."""
        def spread(xs):
            if len(xs) < 2:
                return 0.0
            m = sum(xs) / len(xs)
            return (sum((x - m) ** 2 for x in xs) / len(xs)) ** 0.5
        d = spread(self.demands)
        return round(spread(self.orders) / d, 4) if d > 0 else 0.0

    def snapshot_state(self):
        """Plain JSON. '_engine' holds what restore_state needs."""
        return {'tick': self.tick, 'inventory': list(self.inventory), 'backlog': list(self.backlog),
                'cost': round(self.cost, 4),
                '_engine': {'pipeline': [list(x) for x in self.pipeline], 'incoming': list(self.incoming),
                            'cost': self.cost, 'orders': list(self.orders), 'demands': list(self.demands),
                            'rng': dump_rng(self.rng, _STREAMS)}}

    def restore_state(self, snap):
        extra = snap['_engine']
        self.tick = snap['tick']
        self.inventory, self.backlog = list(snap['inventory']), list(snap['backlog'])
        self.pipeline = [list(x) for x in extra['pipeline']]
        self.incoming, self.cost = list(extra['incoming']), extra['cost']
        self.orders, self.demands = list(extra['orders']), list(extra['demands'])
        load_rng(self.rng, extra['rng'])

    def score(self):
        return round(100.0 / (1.0 + self.cost / self._reference_cost()), 4)
