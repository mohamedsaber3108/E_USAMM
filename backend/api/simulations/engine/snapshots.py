"""Tick snapshot storage (ADR-P04-005): zlib-compressed JSON, one row per tick.

shortcut: every tick is stored; switch to every-N when measured size says so.
"""
import json
import zlib

MAX_PACKED = 1_000_000      # bytes stored per snapshot
MAX_UNPACKED = 5_000_000    # bytes allowed after decompression (zip-bomb guard)


class SnapshotError(ValueError):
    pass


def pack_state(state):
    try:
        raw = json.dumps(state, sort_keys=True, allow_nan=False, separators=(',', ':')).encode()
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
    except (zlib.error, ValueError) as exc:
        if isinstance(exc, SnapshotError):
            raise
        raise SnapshotError('snapshot is damaged') from exc


def save_snapshot(session, tick, state, events=None):
    """Store (or replace) the snapshot for one tick. Replay gives the same bytes."""
    from ..models import SimulationTickSnapshot
    if isinstance(tick, bool) or not isinstance(tick, int) or tick < 0:
        raise SnapshotError('tick must be a whole number, zero or more')
    obj, _ = SimulationTickSnapshot.objects.update_or_create(
        session=session, tick=tick,
        defaults={'state': pack_state(state), 'events': list(events or [])})
    return obj


def load_snapshot(session, tick):
    """Return (state, events) for a tick, or None when there is no row."""
    from ..models import SimulationTickSnapshot
    row = SimulationTickSnapshot.objects.filter(session=session, tick=tick).first()
    if row is None:
        return None
    return unpack_state(row.state), row.events
