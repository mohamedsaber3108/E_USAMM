"""P15 T9: store one embedding vector per chunk (ADR-P15-001, option B: JSON list, no pgvector).

Staff job only. Nothing a learner sees reads these vectors yet (hybrid retrieval is P15-S2-T03).

No AI spend before the global cap is set: with kb.embeddings ON the job still refuses
(report["refused"] == "no_global_cap", one warning in the log) until the owner has saved an
enabled global limit in the AI Cost Control Center (ai_limits.needs_global_cap()).

Spend: one Bedrock embedding call per chunk, through BedrockClient.embed(), so the usual
gates apply and each call is one AIUsageLog row under feature "embedding:kb_ingest", which
the AI Cost Control Center counts. Flag kb.embeddings is OFF by default: with it off no call
is made. Each run is capped by limit (MAX_PER_RUN) so a run cannot spend without bound.

Rights: only chunks from SourceChunk.objects.active() whose source passes ingestion_allowed()
are sent to the model. The report holds counts only.

shortcut: vectors are JSON lists and cosine runs in Python, fine under about 10k chunks
(ADR-P15-001 option B). Move to pgvector when the server offers it.
"""

import logging
import math

from django.utils import timezone

from api.admin_ai.flags import is_enabled
from api.knowledge.models import SourceChunk, ingestion_allowed
from services import ai_limits
from services.ai_service import BedrockClient, embedding_model_id
from services.ai_usage_log import feature_tag

logger = logging.getLogger(__name__)
MAX_FAILURES_IN_A_ROW = 5

FLAG = "kb.embeddings"
FEATURE = "embedding"
TAG = "kb_ingest"
DEFAULT_LIMIT = 50
MAX_PER_RUN = 500


def cosine(a, b):
    """Cosine similarity of two number lists, 0.0 when either is empty or lengths differ."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def embed_pending(limit=DEFAULT_LIMIT, dry_run=False, client=None):
    """Embed active chunks that have no vector for the current model. Returns counts only.

    dry_run counts what would be sent and makes no call. client is for tests.
    """
    try:
        limit = max(1, min(int(limit), MAX_PER_RUN))
    except (TypeError, ValueError):
        limit = DEFAULT_LIMIT
    model_id = embedding_model_id()
    report = {
        "dry_run": bool(dry_run), "flag_on": False, "model": model_id,
        "refused": "", "chunks_pending": 0, "chunks_embedded": 0, "chunks_failed": 0,
        "chunks_skipped_rights": 0,
    }
    report["flag_on"] = bool(is_enabled(FLAG))
    if not report["flag_on"] and not dry_run:
        return report  # flag off: no model call
    if not dry_run and ai_limits.needs_global_cap():
        # Owner rule: no AI spend until the global cap is set in the AI Cost Control Center.
        logger.warning("kb embedding refused: no global AI cap is set (AI Cost Control Center)")
        report["refused"] = "no_global_cap"
        return report
    # Chunks the rights check blocks are skipped without using a slot, so they can never
    # starve the chunks behind them. Only real attempts count toward limit.
    candidates = (
        SourceChunk.objects.active()
        .exclude(embedding_model=model_id, embedding__isnull=False)
        .select_related("document__source")
        .order_by("id")
    )
    client = client or BedrockClient()
    attempts = failures_in_a_row = 0
    with feature_tag(TAG):
        for chunk in candidates.iterator(chunk_size=200):
            if attempts >= limit:
                break
            if not ingestion_allowed(chunk.document.source):  # second rights check
                report["chunks_skipped_rights"] += 1
                continue
            attempts += 1
            report["chunks_pending"] += 1
            if dry_run:
                continue
            vector = client.embed(chunk.text, feature=FEATURE)
            if vector is None:
                report["chunks_failed"] += 1
                failures_in_a_row += 1
                if failures_in_a_row >= MAX_FAILURES_IN_A_ROW:
                    break  # service down or refused: stop, the retry will come back later
                continue
            failures_in_a_row = 0
            SourceChunk.objects.filter(pk=chunk.pk).update(
                embedding=vector, embedding_model=model_id, embedded_at=timezone.now(),
            )
            report["chunks_embedded"] += 1
    return report
