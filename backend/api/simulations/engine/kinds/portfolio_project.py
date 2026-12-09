"""Kind `portfolio_project` (P25-A1): spread a limited budget over projects, with risk events.

spec = {'kind': 'portfolio_project',
        'params': {'budget_per_tick': 1..1000 (100), 'max_ticks': 1..52 (12),
                   'risk_prob': 0..1 (0.15), 'risk_loss': 0..1 (0.3), 'late_factor': 0..1 (0.5)},
        'projects': {id: {'work': 1..100000, 'value': 0..100000, 'deadline': 1..52}}}   1 to 10 projects

Action per tick: {'allocation': {project id: amount}}. Negative or non-number amounts
count as 0 and unknown ids are ignored. If the amounts add up to more than the budget
they are scaled down together. Progress per tick = amount * a seeded factor of 0.8 to 1.2
(stream 'progress'). Each unfinished project may suffer a risk event (stream 'risk') that
removes `risk_loss` of its progress. A project finished after its deadline is worth
`late_factor` of its value. Streams draw once per project per tick whatever happens,
so the stream position depends only on the tick count.
Score 0..100: value earned / total value.
`monte_carlo` replays one fixed allocation over many seeds and returns the spread.
"""
import statistics

from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import check_params, clean_actions, dump_rng, load_rng, num, public_state

KIND = 'portfolio_project'
_BOUNDS = {'budget_per_tick': (1, 1000), 'max_ticks': (1, 52), 'risk_prob': (0, 1),
           'risk_loss': (0, 1), 'late_factor': (0, 1)}
_DEFAULTS = {'budget_per_tick': 100, 'max_ticks': 12, 'risk_prob': 0.15, 'risk_loss': 0.3,
             'late_factor': 0.5}
_MAX_PROJECTS = 10
_MAX_RUNS = 500
_STREAMS = ('progress', 'risk')


def validate_spec(spec):
    params = spec.get('params', {})
    errors = check_params(params, _BOUNDS, _DEFAULTS)
    projects = spec.get('projects')
    if not isinstance(projects, dict) or not 1 <= len(projects) <= _MAX_PROJECTS:
        return errors + [f'projects must be an object with 1 to {_MAX_PROJECTS} entries']
    for pid, pr in projects.items():
        label = f'projects.{str(pid)[:50]}'
        if not isinstance(pid, str) or not isinstance(pr, dict) or set(pr) != {'work', 'value', 'deadline'}:
            errors.append(f'{label} needs a text id and keys work, value, deadline')
            continue
        for key, lo, hi in (('work', 1, 100000), ('value', 0, 100000), ('deadline', 1, 52)):
            if not (num(pr[key]) and lo <= pr[key] <= hi):
                errors.append(f'{label}.{key} must be a number from {lo} to {hi}')
    return errors


class PortfolioWorld:
    def __init__(self, spec, seed, session_id=None):
        errors = validate_spec(spec)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.p = {**_DEFAULTS, **spec.get('params', {})}
        self.projects = {k: dict(v) for k, v in sorted(spec['projects'].items())}
        self.rng = RngStreams(seed, session_id=session_id)
        self.tick = 0
        self.progress = {k: 0.0 for k in self.projects}
        self.finished_at = {}  # project id -> tick it was finished
        self.risk_events = 0

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec, seed, session_id=session_id)

    @property
    def done(self):
        return self.tick >= self.p['max_ticks']

    def _allocation(self, actions):
        raw = clean_actions(actions).get('allocation', {})
        if not isinstance(raw, dict):
            raise WorldConfigError('allocation must be an object')
        amounts = {k: float(v) for k, v in raw.items()
                   if k in self.projects and num(v) and v > 0 and k not in self.finished_at}
        total = sum(amounts.values())
        if total > self.p['budget_per_tick']:
            scale = self.p['budget_per_tick'] / total
            amounts = {k: v * scale for k, v in amounts.items()}
        return amounts

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        amounts = self._allocation(actions)
        self.tick += 1
        for pid, pr in self.projects.items():
            factor = self.rng.stream('progress').uniform(0.8, 1.2)
            hit = self.rng.stream('risk').random() < self.p['risk_prob']
            if pid in self.finished_at:
                continue
            self.progress[pid] = min(pr['work'], self.progress[pid] + amounts.get(pid, 0.0) * factor)
            if hit and self.progress[pid] < pr['work']:
                self.progress[pid] *= 1 - self.p['risk_loss']
                self.risk_events += 1
            if self.progress[pid] >= pr['work']:
                self.finished_at[pid] = self.tick
        return public_state(self.snapshot_state())

    def earned(self):
        total = 0.0
        for pid, tick in self.finished_at.items():
            pr = self.projects[pid]
            total += pr['value'] * (1.0 if tick <= pr['deadline'] else self.p['late_factor'])
        return total

    def snapshot_state(self):
        """Plain JSON. '_engine' holds the RNG positions for restore_state."""
        return {'tick': self.tick, 'progress': {k: round(v, 4) for k, v in self.progress.items()},
                'finished_at': dict(self.finished_at), 'risk_events': self.risk_events,
                '_engine': {'progress': dict(self.progress), 'rng': dump_rng(self.rng, _STREAMS)}}

    def restore_state(self, snap):
        extra = snap['_engine']
        self.tick, self.risk_events = snap['tick'], snap['risk_events']
        self.progress = dict(extra['progress'])
        self.finished_at = dict(snap['finished_at'])
        load_rng(self.rng, extra['rng'])

    def score(self):
        total = sum(pr['value'] for pr in self.projects.values())
        if total <= 0:
            return 0.0
        return round(max(0.0, min(100.0, 100.0 * self.earned() / total)), 4)


def monte_carlo(spec, allocation, runs=100, seed=0):
    """Score spread of one fixed per-tick allocation over `runs` seeds (seed, seed+1, ...)."""
    if not isinstance(runs, int) or isinstance(runs, bool) or not 1 <= runs <= _MAX_RUNS:
        raise WorldConfigError(f'runs must be a whole number from 1 to {_MAX_RUNS}')
    scores = []
    for i in range(runs):
        w = PortfolioWorld.from_spec(spec, seed + i)
        while not w.done:
            w.step({'allocation': allocation})
        scores.append(w.score())
    scores.sort()
    return {'runs': runs, 'mean': round(statistics.fmean(scores), 4), 'p10': scores[int(0.1 * (runs - 1))],
            'p90': scores[int(0.9 * (runs - 1))], 'min': scores[0], 'max': scores[-1]}
