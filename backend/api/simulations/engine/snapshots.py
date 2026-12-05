"""Tick snapshot storage (ADR-P04-005): zlib-compressed JSON, one row per tick.

shortcut: every tick is stored; switch to every-N when measured size says so.
"""
import json
import zlib

from .schema.definition_v2 import MAX_TICKS

MAX_EVENTS = 1000           # events stored per tick
MAX_EVENTS_BYTES = 100_000  # serialized JSON size of the events of one tick
MAX_PACKED = 1_000_000      # bytes stored per snapshot
MAX_UNPACKED = 5_000_000    # bytes allowed after decompression (zip-bomb guard)


class SnapshotError(ValueError):
    pass


def pack_state(state):
    try:
        raw = json.dumps(state, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
    except RecursionError as exc:
        raise SnapshotError('state is nested too deeply') from exc
    except (TypeError, ValueError) as exc:
        raise SnapshotError('state is not plain finite JSON') from exc
    packed = zlib.compress(raw, 6)
    if len(packed) > MAX_PACKED:
        raise SnapshotError('snapshot too large')
    return packed


def unpack_state(blob):
    d = zlib.decompressobj()
    try:
        raw = d.decompress(bytes(blob), MAX_UNPACKED)
        if d.unconsumed_tail or not d.eof:
            raise SnapshotError('snapshot too large or cut off')
        return json.loads(raw)
    except RecursionError as exc:
        raise SnapshotError('snapshot is nested too deeply') from exc
    except (zlib.error, ValueError) as exc:
        if isinstance(exc, SnapshotError):
            raise
        raise SnapshotError('snapshot is damaged') from exc


def save_snapshot(session, tick, state, events=None):
    """Store (or replace) the snapshot for one tick. Replay gives the same bytes."""
    from ..models import SimulationTickSnapshot
    if isinstance(tick, bool) or not isinstance(tick, int) or not 0 <= tick <= MAX_TICKS:
        raise SnapshotError(f'tick must be a whole number from 0 to {MAX_TICKS}')
    if events is None:
        events = []
    if not isinstance(events, (list, tuple)):
        raise SnapshotError('events must be a list')
    if len(events) > MAX_EVENTS:
        raise SnapshotError(f'too many events (more than {MAX_EVENTS})')
    try:
        events_size = len(json.dumps(events, allow_nan=False, separators=(',', ':')).encode())
    except (TypeError, ValueError, RecursionError) as exc:
        raise SnapshotError('events are not plain finite JSON') from exc
    if events_size > MAX_EVENTS_BYTES:
        raise SnapshotError('events too large')
    obj, _ = SimulationTickSnapshot.objects.update_or_create(
        session=session, tick=tick,
        defaults={'state': pack_state(state), 'events': list(events)})
    return obj


def load_snapshot(session, tick):
    """Return (state, events) for a tick, or None when there is no row."""
    from ..models import SimulationTickSnapshot
    row = SimulationTickSnapshot.objects.filter(session=session, tick=tick).first()
    if row is None:
        return None
    return unpack_state(row.state), row.events
