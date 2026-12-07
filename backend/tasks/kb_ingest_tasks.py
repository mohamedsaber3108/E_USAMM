"""Knowledge ingestion job (P15 T6). Runs as an rq job.

Chunks stored documents of sources that pass the rights check. No embeddings,
no AI call, no network. The run row keeps counts only. A crash stores the
error class name only (no message, no trace, no document text).

In tests call run_ingestion_job() directly: it needs no Redis.
"""
import logging

from django.utils import timezone

logger = logging.getLogger(__name__)

JOB_TIMEOUT = 900


def run_ingestion_job(run_id: int):
    from api.knowledge.models import IngestionRun
    from services.kb_ingest import ingest_pending

    run = IngestionRun.objects.filter(pk=run_id).first()
    if run is None or run.status != IngestionRun.STATUS_QUEUED:
        return {"ok": False, "error": "not_queued"}  # never run a row twice
    run.status = IngestionRun.STATUS_RUNNING
    run.started_at = timezone.now()
    run.save(update_fields=["status", "started_at", "updated_at"])
    try:
        report = ingest_pending(source_id=run.source_id, dry_run=False)
        run.status, run.report, run.error = IngestionRun.STATUS_DONE, report, ""
    except Exception as exc:  # record and return; the job must not leave a running row
        logger.error("ingestion run %s failed: %s", run_id, type(exc).__name__)  # no text in logs
        run.status, run.error = IngestionRun.STATUS_FAILED, type(exc).__name__
    run.finished_at = timezone.now()
    run.save(update_fields=["status", "report", "error", "finished_at", "updated_at"])
    return {"ok": run.status == IngestionRun.STATUS_DONE}


def enqueue_ingestion_job(run_id: int):
    """Put the job on the default rq queue."""
    import django_rq

    return django_rq.get_queue("default").enqueue(
        run_ingestion_job, run_id, job_timeout=JOB_TIMEOUT
    )
