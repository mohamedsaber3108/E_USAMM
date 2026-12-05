"""Events engine (P04 T4, S5): state triggers, probability, scripted anchors.

events = {id: {'when': expr, 'at_tick': int, 'probability': 0..1, 'once': bool,
               'effects': {var: amount}, 'message': str}}

An event fires after a tick when ALL the conditions it names hold:
- at_tick: the tick number just computed equals it (a scripted anchor);
- when: the expression is true on the new state (a state trigger);
- probability: a draw from the seeded 'events' stream is below it.
`once` (default true) lets an event fire a single time.

Determinism: events are visited in sorted id order and a probability event draws
exactly one number every tick, even when its other conditions fail or it has
already fired. So the stream position depends only on the tick count, never on
state. Same seed gives the same events; another seed can differ.
An ExprError in `when` logs a warning and the event does not fire (ADR-P04-009).
"""
import logging

from ..core.expr import ExprError, compile_expr, evaluate
from ..core.world import WorldConfigError

logger = logging.getLogger(__name__)

STREAM = 'events'


class EventEngine:
    def __init__(self, events, names, rng_streams):
        self._events = {}
        self._warned = set()
        for eid in sorted(events or {}):
            spec = events[eid]
            if 'when' in spec and not isinstance(spec['when'], str):
                raise WorldConfigError(f'event {str(eid)[:50]}: when must be text')
            self._events[eid] = {
                'when': compile_expr(spec['when'], names) if 'when' in spec else None,
                'at_tick': spec.get('at_tick'),
                'probability': spec.get('probability'),
                'once': spec.get('once', True),
                'effects': dict(spec['effects']),
                'message': spec.get('message', ''),
            }
        self._rng = rng_streams.stream(STREAM)
        self.fired_ids = set()

    def fire(self, tick, state):
        """Return the events that fire at `tick` on `state`: [{id, message, effects}]."""
        out = []
        for eid, ev in self._events.items():
            draw = self._rng.random() if ev['probability'] is not None else None
            if ev['once'] and eid in self.fired_ids:
                continue
            if ev['at_tick'] is not None and tick != ev['at_tick']:
                continue
            if draw is not None and not draw < ev['probability']:
                continue
            if ev['when'] is not None:
                try:
                    if not evaluate(ev['when'], state):
                        continue
                except ExprError as exc:
                    if eid not in self._warned:  # once per event, not once per tick
                        self._warned.add(eid)
                        logger.warning('event %s trigger failed (%s); not fired', eid, exc)
                    continue
            self.fired_ids.add(eid)
            out.append({'id': eid, 'tick': tick, 'message': ev['message'], 'effects': dict(ev['effects'])})
        return out

    def get_state(self):
        """Plain JSON data: which events fired and where the events stream stands."""
        version, internal, gauss = self._rng.getstate()
        return {'fired_ids': sorted(self.fired_ids), 'rng': [version, list(internal), gauss]}

    def set_state(self, data):
        version, internal, gauss = data['rng']
        self._rng.setstate((version, tuple(internal), gauss))
        self.fired_ids = set(data['fired_ids'])
