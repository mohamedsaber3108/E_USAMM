"""P15-S2-T02: leave out duplicate and near-duplicate chunks when a document is chunked.

Exact: a chunk whose checksum is already stored as an active chunk of the SAME source is
dropped (another source keeps its own copy so its citations stay true).
Near: a chunk whose word 5-grams overlap an active chunk of the SAME source by
NEAR_DUPLICATE_JACCARD or more is dropped. Chunks of one new document are also
checked against each other, but never against their own neighbours' overlap
(the chunker overlaps neighbours by 10 to 15 percent, far below the limit).

Pure Python, no AI call, no network. Rights are not touched here: the caller
has already passed the rights check.

shortcut: near-duplicates are compared with the newest NEAR_CANDIDATE_CAP active chunks
of the same source, in Python. Fine for thousands of chunks; store a shingle
fingerprint column or use the vector index before a source grows past that.
"""

import re

from api.knowledge.models import SourceChunk
from services.kb_retrieval import normalize_ar

SHINGLE_WORDS = 5
NEAR_DUPLICATE_JACCARD = 0.9
NEAR_CANDIDATE_CAP = 2000
_WORD = re.compile(r"\w+", re.UNICODE)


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
    """Return (kept, dropped_exact, dropped_near) for the chunks of a new document of source."""
    known = set(
        SourceChunk.objects.filter(
            is_active=True, document__source_id=source.pk,
            checksum__in=[c.checksum for c in chunks],
        ).values_list("checksum", flat=True)
    )
    pool = [
        _shingles(t)
        for t in SourceChunk.objects.filter(
            is_active=True, document__source_id=source.pk
        ).order_by("-id").values_list("text", flat=True)[:NEAR_CANDIDATE_CAP]
    ]
    kept, exact, near = [], 0, 0
    for c in chunks:
        if c.checksum in known:
            exact += 1
            continue
        sh = _shingles(c.text)
        if any(jaccard(sh, p) >= NEAR_DUPLICATE_JACCARD for p in pool):
            near += 1
            continue
        known.add(c.checksum)
        pool.append(sh)
        kept.append(c)
    return kept, exact, near
