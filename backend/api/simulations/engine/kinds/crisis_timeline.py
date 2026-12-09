"""Kind `crisis_timeline` (P25-A1): branching decisions while a clock runs out.

The branching text (for example an Ink story) lives outside the model. This model holds
only ids, time costs and numbers.

spec = {'kind': 'crisis_timeline',
        'params': {'clock': 1..1000 (60)},
        'meters': {name: {'start': 0..100, 'weight': >0..100 (1), 'critical': bool (false)}}   1 to 6
        'start': node id,
        'nodes': {id: {'choices': {choice id: {'time': 1..1000, 'effects': {meter: -100..100},
                                               'next': node id or null}}}}}              1 to 30 nodes
        'escalations': [{'at': 0..1000, 'chance': 0..1, 'effects': {meter: -100..100}}]   optional, max 10
        'timeout_effects': {meter: -100..100}                                              optional

Action: {'choice': choice id} in the current node. It costs its time. Every escalation whose
`at` time has passed fires once, with its chance (stream 'escalation', one draw per escalation
when it comes due). The run ends when a choice leads nowhere, the node has no choices, the clock
is used up (timeout_effects apply once), or a critical meter reaches 0. Meters stay in 0..100.
Each choice takes at least 1 time unit, so every run ends.
Score 0..100: weighted mean of the meters. A run ended by a critical meter at 0 scores at most 20.
"""
from ..core.rng import RngStreams
from ..core.world import WorldConfigError
from ._common import check_params, clamp, clean_actions, dump_rng, load_rng, num, public_state

KIND = 'crisis_timeline'
_BOUNDS = {'clock': (1, 1000)}
_MAX_NODES, _MAX_CHOICES, _MAX_METERS, _MAX_ESC = 30, 6, 6, 10
_FAIL_CAP = 20.0
_STREAMS = ('escalation',)


def _check_effects(label, effects, meters, errors):
    if not isinstance(effects, dict):
        errors.append(f'{label} must be an object')
        return
    for m, d in effects.items():
        if not isinstance(m, str) or m not in meters or not (num(d) and -100 <= d <= 100):
            errors.append(f'{label}.{str(m)[:50]} must name a meter and a number from -100 to 100')


def validate_spec(spec):
    errors = check_params(spec.get('params', {}), _BOUNDS, {})
    meters = spec.get('meters')
    if not isinstance(meters, dict) or not 1 <= len(meters) <= _MAX_METERS:
        return errors + [f'meters must be an object with 1 to {_MAX_METERS} entries']
    for name, m in meters.items():
        if not isinstance(name, str) or not isinstance(m, dict) or set(m) - {'start', 'weight', 'critical'}:
            errors.append(f'meters.{str(name)[:50]} needs a text name and keys start, weight, critical')
            continue
        if not (num(m.get('start', 50)) and 0 <= m.get('start', 50) <= 100):
            errors.append(f'meters.{name}.start must be a number from 0 to 100')
        if not (num(m.get('weight', 1)) and 0 < m.get('weight', 1) <= 100):
            errors.append(f'meters.{name}.weight must be a number above 0, up to 100')
        if not isinstance(m.get('critical', False), bool):
            errors.append(f'meters.{name}.critical must be true or false')
    nodes = spec.get('nodes')
    if not isinstance(nodes, dict) or not 1 <= len(nodes) <= _MAX_NODES:
        return errors + [f'nodes must be an object with 1 to {_MAX_NODES} entries']
    if not isinstance(spec.get('start'), str) or spec['start'] not in nodes:
        errors.append('start must be one of the nodes')
    for nid, node in nodes.items():
        label = f'nodes.{str(nid)[:50]}'
        ch = node.get('choices') if isinstance(node, dict) else None
        if not isinstance(nid, str) or not isinstance(ch, dict) or len(ch) > _MAX_CHOICES:
            errors.append(f'{label} needs a text id and choices (an object with up to {_MAX_CHOICES} entries)')
            continue
        for cid, c in ch.items():
            cl = f'{label}.choices.{str(cid)[:50]}'
            if not isinstance(cid, str) or not isinstance(c, dict) or set(c) != {'time', 'effects', 'next'}:
                errors.append(f'{cl} needs keys time, effects, next')
                continue
            if not (num(c['time']) and 1 <= c['time'] <= 1000):
                errors.append(f'{cl}.time must be a number from 1 to 1000')
            if c['next'] is not None and (not isinstance(c['next'], str) or c['next'] not in nodes):
                errors.append(f'{cl}.next must be a node or null')
            _check_effects(f'{cl}.effects', c['effects'], meters, errors)
    esc = spec.get('escalations', [])
    if not isinstance(esc, list) or len(esc) > _MAX_ESC:
        errors.append(f'escalations must be a list of at most {_MAX_ESC}')
    else:
        for i, e in enumerate(esc):
            if (not isinstance(e, dict) or set(e) != {'at', 'chance', 'effects'}
                    or not (num(e['at']) and 0 <= e['at'] <= 1000) or not (num(e['chance']) and 0 <= e['chance'] <= 1)):
                errors.append(f'escalations[{i}] needs at 0..1000, chance 0..1 and effects')
            else:
                _check_effects(f'escalations[{i}].effects', e['effects'], meters, errors)
    _check_effects('timeout_effects', spec.get('timeout_effects', {}), meters, errors)
    return errors


class CrisisWorld:
    def __init__(self, spec, seed, session_id=None):
        errors = validate_spec(spec)
        if errors:
            raise WorldConfigError('; '.join(errors[:5]))
        self.clock = float(spec.get('params', {}).get('clock', 60))
        self.nodes = spec['nodes']
        self.escalations = [dict(e) for e in spec.get('escalations', [])]
        self.timeout_effects = dict(spec.get('timeout_effects', {}))
        self.meters = {k: float(m.get('start', 50)) for k, m in spec['meters'].items()}
        self.weights = {k: float(m.get('weight', 1)) for k, m in spec['meters'].items()}
        self.critical = [k for k, m in spec['meters'].items() if m.get('critical')]
        self.rng = RngStreams(seed, session_id=session_id)
        self.node = spec['start']
        self.time = 0.0
        self.tick = 0
        self.fired = []  # indexes of escalations already handled
        self.failed = False
        self.timed_out = False
        self.finished = not self.nodes[self.node]['choices']

    @classmethod
    def from_spec(cls, spec, seed, session_id=None):
        if not isinstance(spec, dict) or spec.get('kind') != KIND:
            raise WorldConfigError(f'kind must be {KIND}')
        return cls(spec, seed, session_id=session_id)

    @property
    def done(self):
        return self.finished or self.failed or self.timed_out

    def _apply(self, effects):
        for m, d in effects.items():
            self.meters[m] = clamp(self.meters[m] + d, 0.0, 100.0)

    def _advance_clock(self, new_time):
        self.time = new_time
        for i, e in enumerate(self.escalations):
            if i not in self.fired and e['at'] <= self.time:
                self.fired.append(i)
                if self.rng.stream('escalation').random() < e['chance']:
                    self._apply(e['effects'])
        if any(self.meters[k] <= 0 for k in self.critical):
            self.failed = True
        elif self.time >= self.clock and not self.finished:
            self.timed_out = True
            self._apply(self.timeout_effects)

    def step(self, actions=None):
        if self.done:
            raise WorldConfigError('run is over')
        cid = clean_actions(actions).get('choice')
        choices = self.nodes[self.node]['choices']
        if not isinstance(cid, str) or cid not in choices:
            raise WorldConfigError('choice must be one of the current choices')
        c = choices[cid]
        self.tick += 1
        self._apply(c['effects'])
        self.node = c['next'] if c['next'] is not None else self.node
        self.finished = c['next'] is None or not self.nodes[self.node]['choices']
        self._advance_clock(self.time + c['time'])
        return public_state(self.snapshot_state())

    def available_choices(self):
        return [] if self.done else sorted(self.nodes[self.node]['choices'])

    def snapshot_state(self):
        """Plain JSON. '_engine' holds the RNG positions for restore_state."""
        return {'tick': self.tick, 'node': self.node, 'time': self.time, 'time_left': max(0.0, self.clock - self.time),
                'meters': {k: round(v, 4) for k, v in self.meters.items()},
                'failed': self.failed, 'timed_out': self.timed_out, 'finished': self.finished,
                '_engine': {'meters': dict(self.meters), 'fired': list(self.fired),
                            'rng': dump_rng(self.rng, _STREAMS)}}

    def restore_state(self, snap):
        extra = snap['_engine']
        self.tick, self.node, self.time = snap['tick'], snap['node'], snap['time']
        self.failed, self.timed_out, self.finished = snap['failed'], snap['timed_out'], snap['finished']
        self.meters, self.fired = dict(extra['meters']), list(extra['fired'])
        load_rng(self.rng, extra['rng'])

    def score(self):
        total = sum(self.weights.values())
        s = sum(self.meters[k] * w for k, w in self.weights.items()) / total
        if self.failed:
            s = min(s, _FAIL_CAP)
        return round(clamp(s, 0.0, 100.0), 4)
