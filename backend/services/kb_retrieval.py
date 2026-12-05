"""P15 task 7: keyword retrieval over SourceChunk (no vectors, no new tables).

retrieve(query, ...) returns the best chunks for a text query.

Rights: chunks come only from SourceChunk.objects.active() (skips revoked,
metadata_only and unreviewed sources), and each source is checked again with
ingestion_allowed(). A source that fails either check never returns a chunk.

Score = text rank x authority x freshness.
  text rank  Postgres: full-text rank ('simple' config, language neutral).
             Other databases: share of query terms found (icontains).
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
from django.db.models import Q

from api.knowledge.models import (
    ALLOWED_USE_CHOICES, SourceChunk, ingestion_allowed,
)
from services.source_authority_service import DECAY_RATES, compute_authority_score

MAX_TERMS = 12
MAX_QUERY_CHARS = 500
MAX_LIMIT = 50
CANDIDATE_CAP = 500  # fallback path: rows pulled before Python ranking
FRESHNESS_FLOOR = 0.2
FRESHNESS_UNKNOWN = 0.5

_WORD = re.compile(r"\w+", re.UNICODE)


@dataclass(frozen=True)
class RetrievedChunk:
    chunk: SourceChunk
    score: float
    text_rank: float
    authority: float
    freshness: float


def _terms(query) -> list[str]:
    if not isinstance(query, str):
        return []
    seen = []
    for w in _WORD.findall(query[:MAX_QUERY_CHARS].lower()):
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
    limit: int = 10,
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
    limit = max(1, min(int(limit), MAX_LIMIT))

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
        cutoff = today - timedelta(days=int(max_age_days))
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
        ))
    out.sort(key=lambda r: (-r.score, r.chunk.pk))
    return out[:limit]


def _postgres_ranks(qs, terms):
    from django.contrib.postgres.search import (
        SearchQuery, SearchRank, SearchVector,
    )

    vector = SearchVector("text", "heading_path", config="simple")
    sq = SearchQuery(" ".join(terms), config="simple", search_type="plain")
    rows = (
        qs.annotate(_rank=SearchRank(vector, sq))
        .filter(_rank__gt=0)
        .order_by("-_rank")[:CANDIDATE_CAP]
    )
    return [(c, float(c._rank)) for c in rows]


def _fallback_candidates(qs, terms):
    """icontains path (SQLite and any non-Postgres database)."""
    cond = Q()
    for t in terms:
        cond |= Q(text__icontains=t) | Q(heading_path__icontains=t)
    out = []
    for c in qs.filter(cond).order_by("pk")[:CANDIDATE_CAP]:
        hay = f"{c.heading_path}\n{c.text}".lower()
        hit = sum(1 for t in terms if t in hay)
        if hit:
            out.append((c, hit / len(terms)))
    return out
