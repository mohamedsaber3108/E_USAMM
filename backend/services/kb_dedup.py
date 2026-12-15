"""P15-S2-T02: leave out duplicate and near-duplicate chunks when a document is chunked.

Exact: a chunk whose checksum is already stored as an active chunk of the SAME source is
dropped (another source keeps its own copy so its citations stay true).
Near: a chunk whose word 5-grams overlap an active chunk of the SAME source by at least
the setting KB_NEAR_DUPLICATE_JACCARD is dropped. Default 0.99: only text that is the same
apart from case, punctuation or spacing. A page where a sentence, a number or a date changed
stays below that and is kept. The setting is clamped to 0.5 .. 1.0 (1.0 = exact word match).
Chunks of one new document are also checked against each other, but never against their
own neighbours' overlap (the chunker overlaps neighbours by 10 to 15 percent).

Every dropped chunk is returned as a Dropped row; the caller saves them as ChunkDuplicate so
staff can see what was hidden (ids and numbers only, no text).

Pure Python, no AI call, no network. Rights are not touched here: the caller
has already passed the rights check.

shortcut: near-duplicates are compared with the newest NEAR_CANDIDATE_CAP active chunks
of the same source, in Python. Fine for thousands of chunks; store a shingle
fingerprint column or use the vector index before a source grows past that.
"""

import re
from dataclasses import dataclass
from typing import Optional

from django.conf import settings

from api.knowledge.models import ChunkDuplicate, SourceChunk
from services.kb_retrieval import normalize_ar

SHINGLE_WORDS = 5
DEFAULT_NEAR_JACCARD = 0.99
NEAR_CANDIDATE_CAP = 2000
_WORD = re.compile(r"\w+", re.UNICODE)


@dataclass(frozen=True)
class Dropped:
    chunk: object  # the chunker's Chunk (order, checksum, text)
    kind: str  # ChunkDuplicate.KIND_EXACT or KIND_NEAR
    similarity: float
    matched_chunk_id: Optional[int]  # None: matched another chunk of the same new document


def near_threshold():
    """Setting KB_NEAR_DUPLICATE_JACCARD, clamped to 0.5 .. 1.0; a bad value gives the default."""
    raw = getattr(settings, "KB_NEAR_DUPLICATE_JACCARD", DEFAULT_NEAR_JACCARD)
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return DEFAULT_NEAR_JACCARD
    if val != val:  # NaN
        return DEFAULT_NEAR_JACCARD
    return max(0.5, min(1.0, val))


def _shingles(text):
    words = _WORD.findall(normalize_ar(text or "").lower())
    if len(words) < SHINGLE_WORDS:
        return frozenset([" ".join(words)]) if words else frozenset()
    return frozenset(
        " ".join(words[i:i + SHINGLE_WORDS]) for i in range(len(words) - SHINGLE_WORDS + 1)
    )


def jaccard(a, b):
    """Share of 5-word groups two texts have in common, 0..1 (accepts text or shingle sets)."""
    sa = a if isinstance(a, frozenset) else _shingles(a)
    sb = b if isinstance(b, frozenset) else _shingles(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def drop_duplicates(source, chunks):
    """Return (kept, dropped) for the chunks of a new document of source.

    dropped is a list of Dropped.
    """
    limit = near_threshold()
    known = dict(
        SourceChunk.objects.filter(
            is_active=True, document__source_id=source.pk,
            checksum__in=[c.checksum for c in chunks],
        ).order_by("-id").values_list("checksum", "id")
    )
    pool = [
        (pk, _shingles(t))
        for pk, t in SourceChunk.objects.filter(
            is_active=True, document__source_id=source.pk
        ).order_by("-id").values_list("id", "text")[:NEAR_CANDIDATE_CAP]
    ]
    kept, dropped = [], []
    for c in chunks:
        if c.checksum in known:
            dropped.append(Dropped(c, ChunkDuplicate.KIND_EXACT, 1.0, known[c.checksum]))
            continue
        sh = _shingles(c.text)
        best_pk, best = None, 0.0
        for pk, p in pool:
            s = jaccard(sh, p)
            if s > best:
                best_pk, best = pk, s
        if best >= limit:
            dropped.append(Dropped(c, ChunkDuplicate.KIND_NEAR, round(best, 4), best_pk))
            continue
        known[c.checksum] = None
        pool.append((None, sh))
        kept.append(c)
    return kept, dropped


def save_dropped(document, dropped):
    """Write the ChunkDuplicate rows for a stored document."""
    ChunkDuplicate.objects.bulk_create(
        ChunkDuplicate(
            document=document, order=d.chunk.order, checksum=d.chunk.checksum,
            kind=d.kind, similarity=d.similarity, matched_chunk_id=d.matched_chunk_id,
        )
        for d in dropped
    )
