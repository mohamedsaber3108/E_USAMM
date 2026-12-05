"""Store a document and its chunks for a source that passes the rights check."""

from django.db import transaction

from api.knowledge.models import TITLE_MAX, SourceChunk, SourceDocument
from services.kb_chunker import checksum, chunk_for_source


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
            SourceChunk.objects.bulk_create(
                SourceChunk(
                    document=doc, order=c.order, text=c.text,
                    heading_path=c.heading_path, tokens=c.tokens,
                    checksum=c.checksum,
                )
                for c in chunks
            )
    return doc, created
