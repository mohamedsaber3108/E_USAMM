"""Kind `queue_ops` (P25-A1): a service queue the learner staffs tick by tick.

spec = {'kind': 'queue_ops', 'params': {...}} with these keys (all bounded):
  arrival_rate   mean new jobs per tick (Poisson, seeded)        0..50
  service_rate   jobs one server finishes per tick on average    0.1..20
  max_servers    most servers the learner may run                1..50
  start_servers  servers at tick 0                               1..max_servers
  queue_cap      jobs waiting above this are rejected            1..1000
  patience       a job waiting longer than this ticks gives up   1..100
  sla_ticks      served within this many ticks counts as on time 1..100
  cost_per_server cost of one server for one tick                0..1000
  max_ticks      length of the run                               1..200

Action per tick: {'servers': n}. It is clamped to 1..max_servers. Everything else
is the model: arrivals use stream 'arrivals', service rounding uses stream 'service'.
Score 0..100: 100 * on-time jobs / jobs that arrived, minus up to 30 points for cost.
"""
import math

from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import INT_PARAMS, clean_actions, dump_rng, load_rng, public_state

KIND = 'queue_ops'
_BOUNDS = {
    'arrival_rate': (0, 50), 'service_rate': (0.1, 20), 'max_servers': (1, 50),
    'start_servers': (1, 50), 'queue_cap': (1, 1000), 'patience': (1, 100),
    'sla_ticks': (1, 100), 'cost_per_server': (0, 1000), 'max_ticks': (1, 200),
}
_DEFAULTS = {
    'arrival_rate': 3.0, 'service_rate': 2.0, 'max_servers': 5, 'start_servers': 1,
    'queue_cap': 50, 'patience': 8, 'sla_ticks': 3, 'cost_per_server': 10.0, 'max_ticks': 20,
}
_COST_PENALTY = 30.0
_STREAMS = ('arrivals', 'service')


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def validate_params(params):
    """Return a list of error strings (empty = valid)."""
    if not isinstance(params, dict):
        return ['params must be an object']
    errors = [f'unknown param: {str(k)[:50]}' for k in sorted(k for k in params if k not in _BOUNDS)]
    for k, (lo, hi) in _BOUNDS.items():
        if k in params and not (_num(params[k]) and lo <= params[k] <= hi):
            errors.append(f'{k} must be a number from {lo} to {hi}')
        elif k in params and k in INT_PARAMS and params[k] != int(params[k]):
            errors.append(f'{k} must be a whole number')
    if not errors:
        p = {**_DEFAULTS, **params}
        if p['start_servers'] > p['max_servers']:
            errors.append('start_servers must not be more than max_servers')
    return errors


def _poisson(rng, lam):
    """Knuth's method. lam is at most 50, so exp(-lam) is far from underflow."""
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


class QueueOpsWorld:
    def __init__(self, params, seed, session_id=None):
        errors = validate_params(params)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.p = {**_DEFAULTS, **params}
        self.rng = RngStreams(seed, session_id=session_id)
        self.tick = 0
        self.servers = int(self.p['start_servers'])
        self.queue = []  # arrival tick of each waiting job, oldest first
        self.arrived = self.served = self.on_time = self.abandoned = self.rejected = 0
        self.cost = 0.0

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec.get('params', {}), seed, session_id=session_id)

    @property
    def done(self):
        return self.tick >= self.p['max_ticks']

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        want = clean_actions(actions).get('servers')
        if _num(want):
            self.servers = int(max(1, min(self.p['max_servers'], round(want))))
        self.tick += 1
        for _ in range(_poisson(self.rng.stream('arrivals'), self.p['arrival_rate'])):
            self.arrived += 1
            if len(self.queue) >= self.p['queue_cap']:
                self.rejected += 1
            else:
                self.queue.append(self.tick)
        capacity = self.servers * self.p['service_rate']
        whole = int(capacity)
        if self.rng.stream('service').random() < capacity - whole:
            whole += 1
        for _ in range(min(whole, len(self.queue))):
            arrived_at = self.queue.pop(0)
            self.served += 1
            if self.tick - arrived_at <= self.p['sla_ticks']:
                self.on_time += 1
        kept = [t for t in self.queue if self.tick - t <= self.p['patience']]
        self.abandoned += len(self.queue) - len(kept)
        self.queue = kept
        self.cost += self.servers * self.p['cost_per_server']
        return public_state(self.snapshot_state())

    def snapshot_state(self):
        """Plain JSON of the state. '_engine' holds what restore_state needs (exact cost, queue, RNG)."""
        return {'tick': self.tick, 'servers': self.servers, 'queue': len(self.queue),
                'arrived': self.arrived, 'served': self.served, 'on_time': self.on_time,
                'abandoned': self.abandoned, 'rejected': self.rejected, 'cost': round(self.cost, 2),
                '_engine': {'queue': list(self.queue), 'cost': self.cost,
                            'rng': dump_rng(self.rng, _STREAMS)}}

    def restore_state(self, snap):
        """Put a world built from the same spec and seed back to a snapshot_state() result."""
        for k in ('tick', 'servers', 'arrived', 'served', 'on_time', 'abandoned', 'rejected'):
            setattr(self, k, snap[k])
        extra = snap['_engine']
        self.queue = list(extra['queue'])
        self.cost = extra['cost']
        load_rng(self.rng, extra['rng'])

    def score(self):
        """Number from 0 to 100. Same seed and same actions give the same number."""
        if self.arrived == 0:
            return 100.0
        service = 100.0 * self.on_time / self.arrived
        top = self.p['max_servers'] * self.p['cost_per_server'] * self.p['max_ticks']
        penalty = _COST_PENALTY * min(1.0, self.cost / top) if top > 0 else 0.0
        return round(max(0.0, min(100.0, service - penalty)), 4)
