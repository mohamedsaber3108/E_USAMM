"""Staff-only knowledge base manager endpoints (P15 task 11).

Same permission as the other admin knowledge views (IsAdminUser).
No AI call is made anywhere in this file.
"""

from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from services.kb_retrieval import MAX_LIMIT, MAX_QUERY_CHARS, retrieve

from .models import (
    ALLOWED_USE_METADATA_ONLY, KnowledgeSource, KnowledgeUpdateAlert,
    SourceChunk, SourceDocument, ingestion_allowed,
)

PAGE_SIZE_DEFAULT = 20
PAGE_SIZE_MAX = 100


def _int(value, default, lo, hi):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return max(lo, min(n, hi))


def _page(request, qs):
    """(rows, meta) for ?page= and ?page_size=. Bad numbers fall back to defaults."""
    size = _int(request.query_params.get("page_size"), PAGE_SIZE_DEFAULT, 1, PAGE_SIZE_MAX)
    count = qs.count()
    last = max(1, -(-count // size))
    page = _int(request.query_params.get("page"), 1, 1, last)
    rows = list(qs[(page - 1) * size: page * size])
    return rows, {"count": count, "page": page, "page_size": size, "num_pages": last}


class RightsQueueView(APIView):
    """Active sources whose rights are not reviewed yet."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = KnowledgeSource.objects.filter(
            is_active=True, rights_reviewed_at__isnull=True
        ).order_by("title", "id")
        rows, meta = _page(request, qs)
        results = [
            {
                "id": s.id,
                "title": s.title,
                "title_ar": s.title_ar,
                "allowed_use": s.allowed_use,
                "visibility": s.visibility,
                "vendor": s.vendor,
                "license": s.license,
            }
            for s in rows
        ]
        return Response({**meta, "results": results})


class ChunkPreviewView(APIView):
    """Chunks of one document, in order, paginated. ?document=<id> is required."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        raw = request.query_params.get("document")
        try:
            doc_id = int(raw)
        except (TypeError, ValueError):
            return Response({"detail": "document id required"}, status=400)
        doc = SourceDocument.objects.select_related("source").filter(pk=doc_id).first()
        # Text is shown only when the source may be ingested right now.
        # Unreviewed, metadata_only (use or visibility) and revoked: metadata only.
        show_text = (
            doc is not None
            and ingestion_allowed(doc.source)
            and doc.source.visibility != ALLOWED_USE_METADATA_ONLY
        )
        qs = SourceChunk.objects.filter(document_id=doc_id).order_by("order", "id")
        rows, meta = _page(request, qs)
        results = []
        for c in rows:
            item = {
                "id": c.id,
                "order": c.order,
                "heading_path": c.heading_path,
                "tokens": c.tokens,
                "is_active": c.is_active,
            }
            if show_text:
                item["text"] = c.text[:1000]
            results.append(item)
        return Response({**meta, "text_withheld": not show_text, "results": results})


class TestRetrievalView(APIView):
    """Run the keyword retriever. Returns ranked chunk ids and scores only."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        q = (request.query_params.get("q") or "").strip()[:MAX_QUERY_CHARS]
        if not q:
            return Response({"detail": "q required"}, status=400)
        limit = _int(request.query_params.get("limit"), 10, 1, MAX_LIMIT)
        hits = retrieve(q, limit=limit)
        return Response({
            "query": q,
            "results": [
                {
                    "chunk_id": h.chunk.pk,
                    "document_id": h.chunk.document_id,
                    "source_id": h.chunk.document.source_id,
                    "score": round(h.score, 6),
                    "text_rank": round(h.text_rank, 6),
                    "authority": round(h.authority, 6),
                    "freshness": round(h.freshness, 6),
                }
                for h in hits
            ],
        })


def _alert_json(a):
    return {
        "id": a.id,
        "source": a.source_id,
        "kind": a.kind,
        "detail": a.detail,
        "status": a.status,
        "created_at": a.created_at,
        "acknowledged_by": a.acknowledged_by_id,
        "resolved_by": a.resolved_by_id,
    }


class UpdateAlertListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = KnowledgeUpdateAlert.objects.all()
        status = request.query_params.get("status")
        if status in dict(KnowledgeUpdateAlert.STATUS_CHOICES):
            qs = qs.filter(status=status)
        rows, meta = _page(request, qs)
        return Response({**meta, "results": [_alert_json(a) for a in rows]})


class UpdateAlertStatusView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            alert = KnowledgeUpdateAlert.objects.get(pk=pk)
        except KnowledgeUpdateAlert.DoesNotExist:
            return Response({"detail": "not found"}, status=404)
        data = request.data
        new_status = data.get("status") if hasattr(data, "get") else None
        if not isinstance(new_status, str) or new_status not in dict(
            KnowledgeUpdateAlert.STATUS_CHOICES
        ):
            return Response({"detail": "status must be a known status string"}, status=400)
        try:
            alert.move_to(new_status, request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(_alert_json(alert))
