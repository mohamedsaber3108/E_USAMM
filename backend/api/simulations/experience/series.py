"""P05 T5: per-tick values of chosen variables, read from the tick snapshots.

One query for the whole page. Values are the stored engine state, never computed here.
"""
from ..engine.actions.levers import ActionError
from ..engine.schema.definition_v2 import MAX_TICKS
from ..engine.snapshots import unpack_state
from ..models import SimulationTickSnapshot

DEFAULT_LIMIT = 100
MAX_VARS = 20


def _whole(raw, name, default, low, high):
    if raw is None or raw == '':
        return default
    if not raw.isdigit() or not low <= int(raw) <= high:
        raise ActionError(f'{name} must be a whole number from {low} to {high}')
    return int(raw)


def build_series(session, params):
    """Return one page: {vars, start, ticks, series: {var: [value per tick]}, next_start}."""
    start = _whole(params.get('start'), 'start', 0, 0, MAX_TICKS)
    limit = _whole(params.get('limit'), 'limit', DEFAULT_LIMIT, 1, MAX_TICKS)
    wanted = [v for v in (params.get('vars') or '').split(',') if v]
    if len(wanted) > MAX_VARS:
        raise ActionError(f'at most {MAX_VARS} variables')
    rows = list(SimulationTickSnapshot.objects.filter(session=session, tick__gte=start)
                .order_by('tick').values_list('tick', 'state')[:limit + 1])
    more = len(rows) > limit
    rows = rows[:limit]
    states = [unpack_state(blob) for _, blob in rows]
    if not wanted:
        wanted = sorted(states[0]) if states else []
    elif states:
        unknown = [v for v in wanted if v not in states[0]]
        if unknown:
            raise ActionError('unknown variable: ' + ', '.join(unknown[:3]))
    ticks = [t for t, _ in rows]
    return {
        'session_id': session.pk,
        'vars': wanted,
        'start': start,
        'ticks': ticks,
        'series': {v: [s.get(v) for s in states] for v in wanted},
        'next_start': ticks[-1] + 1 if more else None,
    }
