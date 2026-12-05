"""Seeded RNG streams (ADR-P04-001). Same seed + same stream name = same numbers."""
import hashlib
import random


def derive_seed(session_seed: int, stream: str) -> int:
    digest = hashlib.sha256(f'{int(session_seed)}:{stream}'.encode()).digest()
    return int.from_bytes(digest[:8], 'big')


class RngStreams:
    """Independent named streams (events, noise, npc) from one session seed."""

    def __init__(self, session_seed: int):
        self.seed = int(session_seed)
        self._streams = {}

    def stream(self, name: str) -> random.Random:
        if name not in self._streams:
            self._streams[name] = random.Random(derive_seed(self.seed, name))
        return self._streams[name]
