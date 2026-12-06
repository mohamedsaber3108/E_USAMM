"""
Knowledge Service - Bridges the Knowledge Library with content generation.

Provides:
- Source lookup by domain/topic for AI prompts
- Citation creation after generation
- Quality standard loading per domain
- Generation audit logging
"""

import time
import logging
from typing import Optional
from django.contrib.contenttypes.models import ContentType

logger = logging.getLogger(__name__)


class KnowledgeService:
    """Service layer for knowledge-powered content generation."""

    def get_sources_for_topic(self, topic: str, domain=None, limit: int = 5) -> list:
        """
        Find relevant sources for a topic/domain to include in AI prompts.
        Returns list of dicts with source info for prompt injection.
        """
        from api.knowledge.models import KnowledgeSource

        queryset = KnowledgeSource.objects.filter(is_active=True)

        if domain:
            queryset = queryset.filter(collection__domain=domain)

        # Search by key_topics JSON field and title/description
        topic_matches = queryset.filter(key_topics__contains=[topic])
        if topic_matches.exists():
            sources = topic_matches[:limit]
        else:
            sources = queryset.filter(
                title__icontains=topic
            ) | queryset.filter(
                description__icontains=topic
            )
            sources = sources.distinct()[:limit]

        return [
            {
                "id": s.id,
                "title": s.title,
                "type": s.source_type,
                "authors": s.authors,
                "credibility": s.credibility,
                "url": s.url,
                "key_topics": s.key_topics,
            }
            for s in sources
        ]

    def build_source_context(self, sources: list) -> str:
        """
        Build a prompt-injectable string describing available sources.
        Used by the course generator to ground content in real references.
        """
        if not sources:
            return ""

        lines = ["Reference Sources (cite these where relevant):"]
        for i, src in enumerate(sources, 1):
            line = f"  [{i}] {src['title']}"
            if src.get("authors"):
                line += f" by {src['authors']}"
            if src.get("type"):
                line += f" ({src['type']})"
            lines.append(line)

        return "\n".join(lines)

    def create_citation(self, source_id: int, content_object, **kwargs) -> Optional[object]:
        """
        Create a citation linking a source to any content object.
        """
        from api.knowledge.models import KnowledgeSource, ContentCitation

        try:
            source = KnowledgeSource.objects.get(id=source_id)
            ct = ContentType.objects.get_for_model(content_object)
            citation = ContentCitation.objects.create(
                source=source,
                content_type=ct,
                object_id=content_object.pk,
                **kwargs,
            )
            return citation
        except KnowledgeSource.DoesNotExist:
            logger.warning(f"Source {source_id} not found for citation")
            return None

    def get_quality_standard(self, domain) -> dict:
        """
        Load quality standards for a domain.
        Falls back to defaults if no domain-specific standard exists.
        """
        from api.knowledge.models import QualityStandard

        defaults = {
            "min_sources_per_course": 3,
            "min_sources_per_card": 0,
            "min_quality_score": 70,
            "min_cards_per_course": 35,
            "min_learning_outcomes": 5,
            "require_peer_review": False,
            "max_ai_temperature": 0.8,
            "card_distribution": {},
        }

        if not domain:
            return defaults

        try:
            standard = QualityStandard.objects.get(domain=domain)
            return {
                "min_sources_per_course": standard.min_sources_per_course,
                "min_sources_per_card": standard.min_sources_per_card,
                "min_quality_score": standard.min_quality_score,
                "min_cards_per_course": standard.min_cards_per_course,
                "min_learning_outcomes": standard.min_learning_outcomes,
                "require_peer_review": standard.require_peer_review,
                "max_ai_temperature": standard.max_ai_temperature,
                "card_distribution": standard.card_distribution or {},
            }
        except QualityStandard.DoesNotExist:
            return defaults

    def log_generation(
        self,
        content_object,
        model_id: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        input_tokens: int = 0,
        output_tokens: int = 0,
        generation_time_ms: int = 0,
        quality_score: int = None,
        prompt_version=None,
        metadata: dict = None,
    ) -> object:
        """
        Log an AI generation event for audit trail.
        Auto-approves if quality score >= domain standard.
        """
        from api.knowledge.models import GenerationAudit

        ct = ContentType.objects.get_for_model(content_object)

        status = "pending"
        if quality_score is not None and quality_score >= 70:
            status = "auto_approved"

        audit = GenerationAudit.objects.create(
            content_type=ct,
            object_id=content_object.pk,
            prompt_version=prompt_version,
            model_id=model_id,
            temperature=temperature,
            max_tokens=max_tokens,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            generation_time_ms=generation_time_ms,
            quality_score=quality_score,
            status=status,
            metadata=metadata or {},
        )

        return audit

    def get_active_prompt(self, task: str) -> Optional[object]:
        """Get the active prompt version for a task type."""
        from api.knowledge.models import PromptVersion

        return PromptVersion.objects.filter(
            task=task, is_active=True
        ).first()


QUALITY_BAR_KEY = "quality_bar"
QUALITY_BAR_GATE_ID = "publish_gate"


def record_quality_result(course, score: Optional[int], valid: bool, detail: dict) -> bool:
    """P16 T3: store the publish-gate result on the course's latest GenerationAudit.

    Writes quality_score and metadata["quality_bar"] = {gate, status, detail}.
    Merges into the stored metadata, so the PR 160 fingerprint and signature stay.
    Does not touch status or reviewer, so the save is not an approval change and
    GenerationAudit.save keeps the protected keys. Never sets auto_approved.
    Returns False (and writes nothing) when the course has no audit.
    """
    from django.db import transaction

    from api.knowledge.models import GenerationAudit

    if getattr(course, "pk", None) is None:
        return False
    audit_id = _latest_audit_id(course)
    if audit_id is None:
        return False
    try:
        # Nested atomic = savepoint: a failure here rolls back only this write
        # and leaves the caller's transaction usable.
        with transaction.atomic():
            # Lock the row and re-read it, so the merge starts from the stored
            # metadata (fingerprint and signature included), never a stale copy.
            latest = GenerationAudit.objects.select_for_update().get(pk=audit_id)
            meta = dict(latest.metadata) if isinstance(latest.metadata, dict) else {}
            # quality_bar is an unsigned note for people. It is NOT an approval:
            # nothing may read it to decide that content is approved or fresh.
            meta[QUALITY_BAR_KEY] = {
                "gate": QUALITY_BAR_GATE_ID,
                "status": "pass" if valid else "block",
                "detail": _cap_detail(detail),
            }
            latest.metadata = meta
            if score is not None:
                latest.quality_score = max(0, min(int(score), 32767))
            latest.save(update_fields=["metadata", "quality_score", "updated_at"])
    except GenerationAudit.DoesNotExist:
        return False
    except Exception:
        logger.warning("record_quality_result failed for audit %s", audit_id, exc_info=True)
        return False
    return True


QUALITY_DETAIL_MAX_ITEMS = 50
QUALITY_DETAIL_MAX_CHARS = 300


def _cap_detail(detail) -> dict:
    """Limit blocking_issues and warnings: at most 50 items, 300 chars each."""
    out = dict(detail) if isinstance(detail, dict) else {}
    for key in ("blocking_issues", "warnings"):
        if key in out:
            items = out[key] if isinstance(out[key], (list, tuple)) else [out[key]]
            out[key] = [str(i)[:QUALITY_DETAIL_MAX_CHARS] for i in items[:QUALITY_DETAIL_MAX_ITEMS]]
    return out


def _latest_audit_id(course):
    from api.knowledge.models import GenerationAudit

    return (
        GenerationAudit.objects.filter(
            content_type=ContentType.objects.get_for_model(course),
            object_id=course.pk,
        )
        .order_by("-created_at", "-id")
        .values_list("id", flat=True)
        .first()
    )


_knowledge_service = None


def get_knowledge_service() -> KnowledgeService:
    global _knowledge_service
    if _knowledge_service is None:
        _knowledge_service = KnowledgeService()
    return _knowledge_service
