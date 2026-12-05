"""P15 task 7: keyword retrieval over SourceChunk (no vectors, no new tables).

retrieve(query, ...) returns the best chunks for a text query.

Rights: chunks come only from SourceChunk.objects.active() (skips revoked,
metadata_only and unreviewed sources), and each source is checked again with
ingestion_allowed(). A source that fails either check never returns a chunk.

Score = text rank x authority x freshness.
  text rank  Both paths match ANY query term (OR). Postgres: full-text rank
             ('simple' config, language neutral). Other databases: share of
             query terms found. Query and stored text are Arabic-normalised
             (normalize_ar) on both paths.
  authority  source_authority_service base score plus its non-recency
             modifiers, 0..1. Recency is left to the freshness factor so age
             is not counted twice.
  freshness  1 - decay rate x age in years (rate from the source's
             recency_decay_domain), never below FRESHNESS_FLOOR. Unknown
             publication date gets FRESHNESS_UNKNOWN.

shortcut: no GIN index (no migration in this task), so Postgres does a
sequential scan over active chunks. Fine for thousands of chunks; add an index
or vectors (task 9) before it grows.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable, Optional, Union

from django.db import connection

from api.knowledge.models import (
    ALLOWED_USE_CHOICES, SourceChunk, ingestion_allowed,
)
from services.source_authority_service import DECAY_RATES, compute_authority_score

MAX_TERMS = 12
MAX_QUERY_CHARS = 500
DEFAULT_LIMIT = 10
MIN_LIMIT = 1
MAX_LIMIT = 50
MIN_AGE_DAYS = 1
MAX_AGE_DAYS = 3650
MAX_CHUNK_CHARS = 2000  # text returned per chunk, ellipsis included
ELLIPSIS = "\u2026"
CANDIDATE_CAP = 500  # rows kept for Python scoring (see _postgres_ranks)
FRESHNESS_FLOOR = 0.2
FRESHNESS_UNKNOWN = 0.5
SUBSTRING_RANK_FLOOR = 0.05

_WORD = re.compile(r"\w+", re.UNICODE)

# Arabic normalisation. One table drives both Python and the Postgres
# translate() call, so query and stored text are folded the same way.
# _AR_FROM[i] maps to _AR_TO[i]; characters past len(_AR_TO) are deleted
# (tashkeel U+064B..U+0652, dagger alef U+0670, tatweel U+0640).
_AR_FROM = "\u0623\u0625\u0622\u0671\u0629\u0649" "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0640"
_AR_TO = "\u0627\u0627\u0627\u0627\u0647\u064a"  # alef x4 -> ا, ة -> ه, ى -> ي
_AR_TABLE = str.maketrans(
    {f: (_AR_TO[i] if i < len(_AR_TO) else None) for i, f in enumerate(_AR_FROM)}
)


def normalize_ar(text) -> str:
    """Fold Arabic spelling variants: drop tashkeel and tatweel, أ إ آ ٱ -> ا,
    ة -> ه, ى -> ي. Non-strings give ''. Other text is returned unchanged."""
    if not isinstance(text, str):
        return ""
    return text.translate(_AR_TABLE)


def _clamp_int(value, default, lo, hi):
    """int(value) clamped to lo..hi; anything not a number gives default."""
    if isinstance(value, bool):
        return default
    try:
        n = int(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return max(lo, min(n, hi))


def _cap_text(text: str) -> str:
    if len(text) <= MAX_CHUNK_CHARS:
        return text
    return text[: MAX_CHUNK_CHARS - len(ELLIPSIS)] + ELLIPSIS


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: SourceChunk
    score: float
    text_rank: float
    authority: float
    freshness: float
    text: str = ""  # chunk.text capped at MAX_CHUNK_CHARS; use this, not chunk.text


def _terms(query) -> list[str]:
    if not isinstance(query, str):
        return []
    seen = []
    # normalise before splitting: tashkeel marks are not \w and would cut words
    for w in _WORD.findall(normalize_ar(query[:MAX_QUERY_CHARS]).lower()):
        if len(w) >= 2 and w not in seen:
            seen.append(w)
    return seen[:MAX_TERMS]


def _authority(source) -> float:
    r = compute_authority_score(source)
    non_recency = sum(
        m["value"] for m in r["modifiers"] if m["type"] != "recency_penalty"
    )
    return max(0, min(100, r["base_score"] + non_recency)) / 100.0


def _freshness(source, today: date) -> float:
    if not source.publication_date:
        return FRESHNESS_UNKNOWN
    age_years = max(0.0, (today - source.publication_date).days / 365.25)
    rate = DECAY_RATES.get(source.recency_decay_domain or "moderate", 0.05)
    return max(FRESHNESS_FLOOR, 1.0 - rate * age_years)


def _as_list(value) -> Optional[list]:
    if value is None:
        return None
    if isinstance(value, str):
        return [value]
    return list(value)


def retrieve(
    query: str,
    *,
    vendor: Optional[str] = None,
    allowed_use: Union[str, Iterable[str], None] = None,
    min_authority: Optional[float] = None,
    max_age_days: Optional[int] = None,
    limit: int = DEFAULT_LIMIT,
) -> list[RetrievedChunk]:
    """Best chunks for query, highest score first. Empty list when nothing fits.

    vendor         exact match, case-insensitive, on KnowledgeSource.vendor.
    allowed_use    one level or several; narrows within what rights allow.
    min_authority  0..100, on the authority score (see module doc).
    max_age_days   source publication_date must be this recent. A source with
                   no publication date is left out when this is set.
    """
    terms = _terms(query)
    if not terms:
        return []
    limit = _clamp_int(limit, DEFAULT_LIMIT, MIN_LIMIT, MAX_LIMIT)
    max_age_days = (
        None if max_age_days is None
        else _clamp_int(max_age_days, None, MIN_AGE_DAYS, MAX_AGE_DAYS)
    )

    qs = SourceChunk.objects.active().filter(
        document__source__is_active=True
    ).select_related("document__source")

    if vendor:
        qs = qs.filter(document__source__vendor__iexact=vendor)
    uses = _as_list(allowed_use)
    if uses is not None:
        valid = {k for k, _ in ALLOWED_USE_CHOICES}
        qs = qs.filter(document__source__allowed_use__in=[u for u in uses if u in valid])
    today = date.today()
    if max_age_days is not None:
        cutoff = today - timedelta(days=max_age_days)
        qs = qs.filter(document__source__publication_date__gte=cutoff)

    ranks = _postgres_ranks(qs, terms) if connection.vendor == "postgresql" else None
    if ranks is None:
        candidates = _fallback_candidates(qs, terms)
    else:
        candidates = ranks

    out = []
    authority_cache: dict = {}
    for chunk, text_rank in candidates:
        source = chunk.document.source
        if not ingestion_allowed(source):  # second rights check, never skipped
            continue
        if source.pk not in authority_cache:
            authority_cache[source.pk] = (
                _authority(source), _freshness(source, today)
            )
        authority, freshness = authority_cache[source.pk]
        if min_authority is not None and authority * 100 < min_authority:
            continue
        out.append(RetrievedChunk(
            chunk=chunk,
            score=text_rank * authority * freshness,
            text_rank=text_rank, authority=authority, freshness=freshness,
            text=_cap_text(chunk.text or ""),
        ))
    out.sort(key=lambda r: (-r.score, r.chunk.pk))
    return out[:limit]


def _folded_sql(name):
    """translate(column, _AR_FROM, _AR_TO): the SQL twin of normalize_ar."""
    from django.db.models import F, Func, TextField, Value

    return Func(
        F(name), Value(_AR_FROM), Value(_AR_TO), function="translate",
        output_field=TextField(),
    )


def _postgres_ranks(qs, terms):
    from django.contrib.postgres.search import (
        SearchQuery, SearchRank, SearchVector,
    )
    from django.db.models import Q

    # Terms are already normalised (see _terms) and contain only \w characters.
    # Stored text is folded the same way inside the database: translate() maps
    # the same _AR_FROM/_AR_TO table, and drops the extra characters.
    # OR query, like the fallback: any term may match; more terms rank higher.
    folded = _folded_sql

    vector = SearchVector(folded("text"), folded("heading_path"), config="simple")
    sq = SearchQuery(
        " | ".join(f"'{t}'" for t in terms), config="simple", search_type="raw"
    )
    # shortcut: only the CANDIDATE_CAP best by text rank reach Python scoring,
    # and authority and freshness are applied after that cut. On a big corpus a
    # chunk with a weaker text match but a much better source can be missed.
    # Upgrade: push authority and freshness into SQL, or raise the cap.
    # A full-word tsquery match misses a term that sits inside a longer stored
    # word (query مستشفي vs stored المستشفي, with the article attached). The
    # fallback path matches by substring, so match by substring here too, on
    # the folded columns, and keep the tsquery rank for ordering.
    any_term = Q()
    for t in terms:
        any_term |= Q(_ft__icontains=t) | Q(_fh__icontains=t)
    rows = (
        qs.annotate(
            _ft=folded("text"), _fh=folded("heading_path"),
            _rank=SearchRank(vector, sq),
        )
        .filter(Q(_rank__gt=0) | any_term)
        .order_by("-_rank", "pk")[:CANDIDATE_CAP]
    )
    # A substring-only hit has rank 0; give it a small floor so it still scores.
    return [(c, max(float(c._rank), SUBSTRING_RANK_FLOOR)) for c in rows]


def _fallback_candidates(qs, terms):
    """Non-Postgres path (SQLite). OR match, same as the Postgres path.

    Stored text is folded with normalize_ar in Python, because SQLite cannot do
    it in SQL, so rows are scanned in pk order (iterator, no row-count limit)
    and only matches are kept.
    shortcut: full scan; first CANDIDATE_CAP matches by pk, so later matches
    can be missed. Fine for dev/test sizes; Postgres is the production path.
    """
    out = []
    for c in qs.order_by("pk").iterator(chunk_size=CANDIDATE_CAP):
        hay = normalize_ar(f"{c.heading_path}\n{c.text}").lower()
        hit = sum(1 for t in terms if t in hay)
        if hit:
            out.append((c, hit / len(terms)))
            if len(out) >= CANDIDATE_CAP:
                break
    return out
