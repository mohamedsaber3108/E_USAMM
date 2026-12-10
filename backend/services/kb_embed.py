"""P15 T9: store one embedding vector per chunk (ADR-P15-001, option B: JSON list, no pgvector).

Staff job only. Nothing a learner sees reads these vectors yet (hybrid retrieval is P15-S2-T03).

Spend: one Bedrock embedding call per chunk, through BedrockClient.embed(), so the usual
gates apply and each call is one AIUsageLog row under feature "embedding:kb_ingest", which
the AI Cost Control Center counts. Flag kb.embeddings is OFF by default: with it off no call
is made. Each run is capped by limit (MAX_PER_RUN) so a run cannot spend without bound.

Rights: only chunks from SourceChunk.objects.active() whose source passes ingestion_allowed()
are sent to the model. The report holds counts only.

shortcut: vectors are JSON lists and cosine runs in Python, fine under about 10k chunks
(ADR-P15-001 option B). Move to pgvector when the server offers it.
"""

import math

from django.utils import timezone

from api.admin_ai.flags import is_enabled
from api.knowledge.models import SourceChunk, ingestion_allowed
from services.ai_service import BedrockClient, embedding_model_id
from services.ai_usage_log import feature_tag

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
        "chunks_pending": 0, "chunks_embedded": 0, "chunks_failed": 0,
        "chunks_skipped_rights": 0,
    }
    report["flag_on"] = bool(is_enabled(FLAG))
    if not report["flag_on"] and not dry_run:
        return report  # flag off: no model call
    pending = (
        SourceChunk.objects.active()
        .exclude(embedding_model=model_id, embedding__isnull=False)
        .select_related("document__source")
        .order_by("id")[:limit]
    )
    client = client or BedrockClient()
    with feature_tag(TAG):
        for chunk in pending:
            if not ingestion_allowed(chunk.document.source):  # second rights check
                report["chunks_skipped_rights"] += 1
                continue
            report["chunks_pending"] += 1
            if dry_run:
                continue
            vector = client.embed(chunk.text, feature=FEATURE)
            if vector is None:
                report["chunks_failed"] += 1
                continue
            SourceChunk.objects.filter(pk=chunk.pk).update(
                embedding=vector, embedding_model=model_id, embedded_at=timezone.now(),
            )
            report["chunks_embedded"] += 1
    return report
