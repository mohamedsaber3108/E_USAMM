"""Store a document and its chunks for a source that passes the rights check."""

from django.db import transaction

from api.knowledge.models import TITLE_MAX, RightsError, SourceChunk, SourceDocument
from services.kb_chunker import ChunkInputError, checksum, chunk_for_source
from services.kb_dedup import drop_duplicates, save_dropped


def add_text(source, text, title=""):
    """Save pasted text as a document with no chunks yet (the ingestion job chunks it).

    Same checks as store_document (rights, size), same idempotency by content hash.
    No network, no AI call. Returns (document, created).
    """
    chunk_for_source(source, text)  # rights and size check only; result unused
    with transaction.atomic():
        return SourceDocument.objects.get_or_create(
            source=source, content_hash=checksum(text),
            defaults={"title": (title or "")[:TITLE_MAX], "text": text},
        )


def ingest_pending(source_id=None, dry_run=False):
    """Chunk every stored document that has no chunks, for sources that may be ingested.

    Keyword path only: no embeddings and no AI or paid call is made here.
    Safe to run again: a document that already has chunks is never touched.
    dry_run=True counts what would happen and writes nothing.
    Returns counts only (no document text).
    """
    report = {
        "dry_run": bool(dry_run), "documents_seen": 0, "documents_chunked": 0,
        "documents_skipped_rights": 0, "documents_skipped_inactive": 0,
        "documents_failed": 0, "chunks_created": 0,
        "chunks_duplicate": 0, "chunks_near_duplicate": 0, "documents_all_duplicate": 0,
    }
    qs = SourceDocument.objects.filter(chunks__isnull=True).select_related("source")
    if source_id is not None:
        qs = qs.filter(source_id=source_id)
    for doc_id in list(qs.order_by("id").values_list("pk", flat=True)):
        report["documents_seen"] += 1
        with transaction.atomic():
            doc = (
                SourceDocument.objects.select_for_update()
                .select_related("source").get(pk=doc_id)
            )
            if doc.chunks.exists():  # another run got here first
                report["documents_seen"] -= 1
                continue
            if not doc.is_active or not doc.source.is_active:
                report["documents_skipped_inactive"] += 1
                continue
            try:
                chunks = chunk_for_source(doc.source, doc.text)  # rights check first
            except RightsError:
                report["documents_skipped_rights"] += 1
                continue
            except ChunkInputError:
                report["documents_failed"] += 1
                continue
            chunks, dropped = drop_duplicates(doc.source, chunks)  # P15-S2-T02
            report["chunks_duplicate"] += sum(1 for d in dropped if d.kind == "exact")
            report["chunks_near_duplicate"] += sum(1 for d in dropped if d.kind == "near")
            if not dry_run:
                save_dropped(doc, dropped)  # staff can see what was left out
            if not chunks:  # nothing new in this document: switch it off, never delete
                report["documents_all_duplicate"] += 1
                if not dry_run:
                    SourceDocument.objects.filter(pk=doc.pk).update(is_active=False)
                continue
            report["documents_chunked"] += 1
            report["chunks_created"] += len(chunks)
            if dry_run:
                continue
            SourceChunk.objects.bulk_create(
                SourceChunk(
                    document=doc, order=c.order, text=c.text,
                    heading_path=c.heading_path, tokens=c.tokens, checksum=c.checksum,
                )
                for c in chunks
            )
    return report


def store_document(source, text, title=""):
    """Chunk and save text. Raises RightsError for metadata_only or unreviewed sources.

    Idempotent: the same text for the same source returns the existing document
    and creates no new rows.
    """
    chunks = chunk_for_source(source, text)  # rights check happens first
    digest = checksum(text)
    with transaction.atomic():
        doc, created = SourceDocument.objects.get_or_create(
            source=source, content_hash=digest,
            defaults={"title": (title or "")[:TITLE_MAX], "text": text},
        )
        if not created and not doc.is_active:
            # rights were checked above, so switch the stored copy back on
            SourceChunk.objects.filter(document=doc).update(is_active=True)
            SourceDocument.objects.filter(pk=doc.pk).update(is_active=True)
            doc.is_active = True
        if created:
            chunks, dropped = drop_duplicates(source, chunks)  # P15-S2-T02
            save_dropped(doc, dropped)
            SourceChunk.objects.bulk_create(
                SourceChunk(
                    document=doc, order=c.order, text=c.text,
                    heading_path=c.heading_path, tokens=c.tokens,
                    checksum=c.checksum,
                )
                for c in chunks
            )
    return doc, created
