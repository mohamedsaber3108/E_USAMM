"""Seeded RNG streams (ADR-P04-001). Same seed + same stream name = same numbers."""
import hashlib
import random


def derive_seed(session_seed: int, stream: str) -> int:
    digest = hashlib.sha256(f'{int(session_seed)}:{stream}'.encode()).digest()
    return int.from_bytes(digest[:8], 'big')


def seed_from_session_id(session_id) -> int:
    """Stable seed for old sessions whose seed is null: sha256 of the session id."""
    digest = hashlib.sha256(f'session-id:{session_id}'.encode()).digest()
    return int.from_bytes(digest[:8], 'big')


class RngStreams:
    """Independent named streams (events, noise, npc) from one session seed.

    Old sessions have seed=None. For them pass session_id: the seed is then
    derived from the id, so a replay of the same session gives the same numbers.
    """

    def __init__(self, session_seed, session_id=None):
        self.seed_derived = session_seed is None
        if session_seed is None:
            if session_id is None:
                raise ValueError('seed is null and no session id to derive one from')
            session_seed = seed_from_session_id(session_id)
        self.seed = int(session_seed)
        self._streams = {}

    def stream(self, name: str) -> random.Random:
        if name not in self._streams:
            self._streams[name] = random.Random(derive_seed(self.seed, name))
        return self._streams[name]
