"""Decision log: every learner action with its client id, and replay from the log.

An entry is {'id': client action id, 'tick': tick it was sent at, 'action': lever id,
'value': number}. The same id sent again with the same content is a replay and
changes nothing. The same id with other content is a DecisionConflict (HTTP 409).
Entries sent at tick t are applied by the first step that starts at tick t.

The world is not stored. It is rebuilt by replaying the log from the seed, which
gives the same state every time (same seed, same actions, same result).
shortcut: replay costs O(ticks) per request (at most MAX_TICKS steps); store the
world or use the tick snapshots as checkpoints if this shows up in profiling.
"""
import re

from ..kinds.stocks_flows import StocksFlowsWorld
from .levers import ActionError, resolve_lever

MAX_LOG = 2000
_ID = re.compile(r'^[A-Za-z0-9_-]{1,64}$')


class DecisionConflict(ValueError):
    pass


def record(log, definition, action_id, tick, lever_id, value):
    """Return (entry, replayed). Appends to `log` only when the entry is new."""
    if not isinstance(action_id, str) or not _ID.match(action_id):
        raise ActionError('action_id must be 1 to 64 letters, digits, - or _')
    resolve_lever(definition, lever_id, value)
    for e in log:
        if e['id'] == action_id:
            if e['action'] == lever_id and e['value'] == float(value):
                return e, True
            raise DecisionConflict('action_id was already used for a different action')
    if len(log) >= MAX_LOG:
        raise ActionError(f'too many actions (more than {MAX_LOG})')
    entry = {'id': action_id, 'tick': tick, 'action': lever_id, 'value': float(value)}
    log.append(entry)
    return entry, False


def pending_for_tick(log, definition, tick):
    """{variable: value} the next step from `tick` will apply. Later entries win."""
    out = {}
    for e in log:
        if e['tick'] == tick:
            var, value = resolve_lever(definition, e['action'], e['value'])
            out[var] = value
    return out


def rebuild(spec, seed, session_id, log, tick):
    """Replay `tick` steps from the seed. Return (world, {tick: [events fired at it]})."""
    world = StocksFlowsWorld.from_spec(spec, seed, session_id=session_id)
    definition = spec['definition']
    for t in range(tick):
        world.step(pending_for_tick(log, definition, t))
    by_tick = {}
    for ev in world.event_log:
        by_tick.setdefault(ev['tick'], []).append(ev)
    return world, by_tick
