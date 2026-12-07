"""Staff-only knowledge base manager endpoints (P15 task 11).

Same permission as the other admin knowledge views (IsAdminUser).
No AI call is made anywhere in this file.
"""

from django.conf import settings
from django.db import transaction
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit
from services.kb_chunker import ChunkInputError, chunk_for_source
from services.kb_ingest import add_text, ingest_pending
from services.kb_retrieval import MAX_LIMIT, MAX_QUERY_CHARS, retrieve
from tasks.kb_ingest_tasks import enqueue_ingestion_job

from .activation import run_checks
from .models import (
    ALLOWED_USE_METADATA_ONLY, IngestionRun, KnowledgeAsset, KnowledgeSource, KnowledgeUpdateAlert,
    RightsError, SourceChunk, SourceDocument, ingestion_allowed,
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
        # P15-S2-T05 kill switch (default ON): KB_CHUNK_TEXT_PREVIEW_ENABLED=0 withholds all text.
        if not getattr(settings, "KB_CHUNK_TEXT_PREVIEW_ENABLED", True):
            show_text = False
        qs = SourceChunk.objects.filter(document_id=doc_id).order_by("order", "id")
        rows, meta = _page(request, qs)
        if show_text:
            # Reading stored source text is a staff action worth a trail (best effort).
            audit.record(
                request.user, "view_chunks", "SourceDocument", object_id=doc_id,
                object_repr=doc.source.title, request=request, strict=False,
                changes={"page": meta["page"], "chunks": len(rows)},
            )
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
        audit.record(
            request.user, "test_retrieval", "KnowledgeSource", object_repr=q[:100],
            request=request, strict=False, changes={"hits": len(hits), "limit": limit},
        )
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


def _run_json(r):
    return {
        "id": r.id,
        "source": r.source_id,
        "status": r.status,
        "report": r.report,
        "error": r.error,
        "requested_by": r.requested_by_id,
        "created_at": r.created_at,
        "started_at": r.started_at,
        "finished_at": r.finished_at,
    }


class ActivationCheckView(APIView):
    """P15-S2-T06: read-only checklist for turning the public library on."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response(run_checks())


class IngestionView(APIView):
    """Staff: status line (GET) and trigger (POST) for the chunking job (P15 T6).

    No embeddings and no AI call. POST body (all optional):
      source   knowledge source id; empty = every source that may be ingested
      text     pasted document text (needs source); saved, then chunked by the job
      title    title for pasted text
      dry_run  true = count only, write nothing, answer at once
    """

    permission_classes = [IsAdminUser]

    def get(self, request):
        runs = IngestionRun.objects.order_by("-created_at", "-id")[:5]
        return Response({
            "chunks_active": SourceChunk.objects.active().count(),
            "documents_pending": SourceDocument.objects.filter(chunks__isnull=True).count(),
            "runs": [_run_json(r) for r in runs],
        })

    def post(self, request):
        data = request.data if hasattr(request.data, "get") else {}
        raw_source, text, title = data.get("source"), data.get("text"), data.get("title", "")
        dry_run = data.get("dry_run") in (True, "true", "True", "1", 1)
        if isinstance(raw_source, bool) or (
            raw_source not in (None, "") and not isinstance(raw_source, (int, str))
        ):
            return Response({"detail": "source must be an id"}, status=400)
        source = None
        if raw_source not in (None, ""):
            try:
                source = KnowledgeSource.objects.filter(pk=int(raw_source)).first()
            except (TypeError, ValueError):
                return Response({"detail": "source must be an id"}, status=400)
            if source is None:
                return Response({"detail": "source not found"}, status=404)
        if text is not None:
            if not isinstance(text, str) or not isinstance(title, str):
                return Response({"detail": "text and title must be strings"}, status=400)
            if source is None:
                return Response({"detail": "source is required with text"}, status=400)
            try:
                if dry_run:
                    n = len(chunk_for_source(source, text))
                    return Response({"dry_run": True, "report": {
                        "documents_chunked": 1, "chunks_created": n}})
                add_text(source, text, title)
            except RightsError as exc:
                return Response({"detail": str(exc)}, status=400)
            except ChunkInputError as exc:
                return Response({"detail": str(exc)}, status=400)
        if dry_run:
            report = ingest_pending(source_id=source.pk if source else None, dry_run=True)
            return Response({"dry_run": True, "report": report})
        with transaction.atomic():
            run = IngestionRun.objects.create(source=source, requested_by=request.user)
            audit.record(
                request.user, "ingest", "IngestionRun", object_id=run.pk,
                object_repr=f"source {source.pk}" if source else "all sources",
                changes={"source": source.pk if source else None, "pasted_text": text is not None},
                request=request,
            )
        try:
            enqueue_ingestion_job(run.pk)
        except Exception as exc:  # queue down: say so, keep the row
            run.status, run.error = IngestionRun.STATUS_FAILED, type(exc).__name__
            run.save(update_fields=["status", "error", "updated_at"])
            return Response(_run_json(run), status=503)
        return Response(_run_json(run), status=202)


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


def _assets_enabled():
    from django.conf import settings

    return bool(getattr(settings, "KB_ASSETS_ENABLED", False))


def _asset_json(a):
    return {
        "id": a.id,
        "kind": a.kind,
        "concept": a.concept_id,
        "concept_name": a.concept.name_en,
        "concept_name_ar": a.concept.name_ar,
        "language": a.language,
        "text": a.text[:500],
        "text_ar": a.text_ar[:500],
        "status": a.status,
        "citation_count": a.citations.count(),
        "reviewed_by": a.reviewed_by_id,
    }


class KnowledgeAssetListView(APIView):
    """Staff: list assets (P16 S2 T1). ?status= and ?kind= filter. Off by KB_ASSETS_ENABLED."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        if not _assets_enabled():
            return Response({"enabled": False, "count": 0, "page": 1, "page_size": 0,
                             "num_pages": 1, "results": []})
        qs = KnowledgeAsset.objects.select_related("concept").order_by("-updated_at", "-id")
        status = request.query_params.get("status")
        if status in dict(KnowledgeAsset.STATUS_CHOICES):
            qs = qs.filter(status=status)
        kind = request.query_params.get("kind")
        if kind in dict(KnowledgeAsset.KIND_CHOICES):
            qs = qs.filter(kind=kind)
        rows, meta = _page(request, qs)
        body = {"enabled": True, **meta, "results": [_asset_json(a) for a in rows]}
        from services import kb_asset_quota

        if kb_asset_quota.quota_enabled():
            body["quota"] = {"need": kb_asset_quota.quota_min(),
                             "shortfalls": kb_asset_quota.concept_shortfalls(limit=20)}
        return Response(body)


class KnowledgeAssetStatusView(APIView):
    """Staff: approve or retire one asset. A person decides, never the AI."""

    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        from django.core.exceptions import ValidationError

        if not _assets_enabled():
            return Response({"detail": "assets are switched off"}, status=404)
        asset = KnowledgeAsset.objects.select_related("concept").filter(pk=pk).first()
        if asset is None:
            return Response({"detail": "not found"}, status=404)
        data = request.data
        new_status = data.get("status") if hasattr(data, "get") else None
        if not isinstance(new_status, str) or new_status not in dict(KnowledgeAsset.STATUS_CHOICES):
            return Response({"detail": "status must be a known status string"}, status=400)
        old = asset.status
        try:
            with transaction.atomic():
                asset.set_status(new_status, request.user)
                audit.record(
                    request.user, "update", "KnowledgeAsset", object_id=asset.pk,
                    object_repr=f"{asset.kind} {old} -> {new_status}",
                    changes={"status": [old, new_status]}, request=request,
                )
        except ValidationError as exc:
            return Response({"detail": "; ".join(exc.messages)}, status=400)
        return Response(_asset_json(asset))
