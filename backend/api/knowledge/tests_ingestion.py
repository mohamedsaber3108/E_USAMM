"""P15 T6: ingestion job, command, staff endpoint. No embeddings, no AI call."""

from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.knowledge.models import (
    IngestionRun, KnowledgeSource, SourceChunk, SourceDocument,
)
from services.kb_chunker import MAX_TOKENS
from services.kb_retrieval import retrieve
from tasks.kb_ingest_tasks import run_ingestion_job

INGEST = "/api/v1/knowledge/kb-manager/ingest/"


def long_text():
    parts = []
    for h in ("Storage", "Compute", "Network"):
        parts.append(f"# {h}\n")
        parts.append(" ".join(
            f"Sentence {i} about {h.lower()} buckets and objects in the cloud." for i in range(160)
        ))
        parts.append("")
    return "\n".join(parts)


def reviewed_source(title="Ingest src", **kw):
    return KnowledgeSource.objects.create(
        title=title, allowed_use="grounding_only", rights_reviewed_at=timezone.now(), **kw
    )


def run_command(*args):
    out = StringIO()
    call_command("ingest_knowledge", *args, stdout=out)
    import json
    return json.loads(out.getvalue())


class Base(TestCase):
    def setUp(self):
        KnowledgeSource.objects.all().delete()  # drop migration-seeded sources


class CommandTests(Base):
    def test_chunks_are_created_in_order_within_limits(self):
        src = reviewed_source()
        doc = SourceDocument.objects.create(source=src, text=long_text(), content_hash="h1")
        report = run_command()
        chunks = list(SourceChunk.objects.filter(document=doc).order_by("order"))
        self.assertGreater(len(chunks), 1)
        self.assertEqual([c.order for c in chunks], list(range(len(chunks))))
        self.assertTrue(all(c.tokens <= MAX_TOKENS for c in chunks))
        self.assertTrue(any(c.heading_path for c in chunks))
        self.assertEqual(report["chunks_created"], len(chunks))
        self.assertEqual(report["documents_chunked"], 1)

    def test_run_twice_is_idempotent(self):
        src = reviewed_source()
        SourceDocument.objects.create(source=src, text=long_text(), content_hash="h1")
        run_command()
        n = SourceChunk.objects.count()
        second = run_command()
        self.assertEqual(SourceChunk.objects.count(), n)
        self.assertEqual(second["chunks_created"], 0)
        self.assertEqual(second["documents_seen"], 0)

    def test_dry_run_writes_nothing(self):
        src = reviewed_source()
        SourceDocument.objects.create(source=src, text=long_text(), content_hash="h1")
        report = run_command("--dry-run")
        self.assertTrue(report["dry_run"])
        self.assertGreater(report["chunks_created"], 0)
        self.assertEqual(SourceChunk.objects.count(), 0)
        self.assertEqual(IngestionRun.objects.count(), 0)

    def test_unreviewed_source_gets_no_chunks(self):
        src = reviewed_source()
        doc = SourceDocument.objects.create(source=src, text=long_text(), content_hash="h1")
        KnowledgeSource.objects.filter(pk=src.pk).update(rights_reviewed_at=None)
        report = run_command()
        self.assertEqual(report["documents_skipped_rights"], 1)
        self.assertEqual(SourceChunk.objects.filter(document=doc).count(), 0)

    def test_metadata_only_source_gets_no_chunks(self):
        src = reviewed_source()
        doc = SourceDocument.objects.create(source=src, text=long_text(), content_hash="h1")
        KnowledgeSource.objects.filter(pk=src.pk).update(allowed_use="metadata_only")
        report = run_command()
        self.assertEqual(report["documents_skipped_rights"], 1)
        self.assertEqual(SourceChunk.objects.filter(document=doc).count(), 0)

    def test_downgraded_source_documents_are_switched_off_and_skipped(self):
        src = reviewed_source()
        doc = SourceDocument.objects.create(source=src, text=long_text(), content_hash="h1")
        src.allowed_use = "metadata_only"
        src.save()
        report = run_command()
        self.assertEqual(report["documents_skipped_inactive"], 1)
        self.assertEqual(SourceChunk.objects.filter(document=doc).count(), 0)

    def test_source_filter_and_unknown_source(self):
        a, b = reviewed_source("A"), reviewed_source("B")
        SourceDocument.objects.create(source=a, text=long_text(), content_hash="ha")
        db = SourceDocument.objects.create(source=b, text=long_text(), content_hash="hb")
        run_command("--source", str(a.pk))
        self.assertEqual(SourceChunk.objects.filter(document=db).count(), 0)
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            run_command("--source", "999999")

    def test_bad_text_is_counted_not_fatal(self):
        src = reviewed_source()
        SourceDocument.objects.create(source=src, text="   ", content_hash="blank")
        SourceDocument.objects.create(source=src, text=long_text(), content_hash="ok")
        report = run_command()
        self.assertEqual(report["documents_failed"], 1)
        self.assertEqual(report["documents_chunked"], 1)

    def test_no_ai_call_is_made(self):
        src = reviewed_source()
        SourceDocument.objects.create(source=src, text=long_text(), content_hash="h1")
        with mock.patch("services.ai_service.BedrockClient") as bedrock:
            run_command()
        bedrock.assert_not_called()

    def test_retrieval_finds_ingested_chunks(self):
        src = reviewed_source()
        SourceDocument.objects.create(source=src, text=long_text(), content_hash="h1")
        self.assertEqual(retrieve("buckets"), [])
        run_command()
        self.assertTrue(retrieve("buckets"))


class EndpointTests(Base):
    def setUp(self):
        super().setUp()
        User = get_user_model()
        self.learner = User.objects.create_user(email="i_learner@example.com", password="x-Pass-12345")
        self.staff = User.objects.create_user(
            email="i_staff@example.com", password="x-Pass-12345", is_staff=True
        )

    def client_for(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c

    def test_non_staff_refused(self):
        for who in (None, self.learner):
            c = self.client_for(who)
            self.assertIn(c.get(INGEST).status_code, (401, 403))
            self.assertIn(c.post(INGEST, {}, format="json").status_code, (401, 403))
        self.assertEqual(IngestionRun.objects.count(), 0)

    def test_paste_then_job_creates_chunks_and_status_line(self):
        src = reviewed_source()
        c = self.client_for(self.staff)
        with mock.patch("django_rq.get_queue") as get_queue:
            r = c.post(INGEST, {"source": src.pk, "text": long_text(), "title": "T"}, format="json")
        self.assertEqual(r.status_code, 202)
        get_queue.return_value.enqueue.assert_called_once()
        run_id = r.json()["id"]
        self.assertEqual(r.json()["status"], "queued")
        self.assertEqual(SourceChunk.objects.count(), 0)  # the job has not run yet
        self.assertEqual(run_ingestion_job(run_id), {"ok": True})
        run = IngestionRun.objects.get(pk=run_id)
        self.assertEqual(run.status, "done")
        self.assertEqual(run.report["documents_chunked"], 1)
        self.assertGreater(SourceChunk.objects.count(), 1)
        status = c.get(INGEST).json()
        self.assertEqual(status["runs"][0]["status"], "done")
        self.assertEqual(status["documents_pending"], 0)
        self.assertGreater(status["chunks_active"], 1)
        self.assertEqual(
            AdminAuditLog.objects.filter(model_name="IngestionRun", object_id=str(run_id)).count(), 1
        )

    def test_same_run_is_not_run_twice(self):
        src = reviewed_source()
        run = IngestionRun.objects.create(source=src)
        self.assertEqual(run_ingestion_job(run.pk), {"ok": True})
        self.assertEqual(run_ingestion_job(run.pk), {"ok": False, "error": "not_queued"})

    def test_paste_into_metadata_only_source_is_refused(self):
        src = KnowledgeSource.objects.create(title="Closed")
        r = self.client_for(self.staff).post(
            INGEST, {"source": src.pk, "text": long_text()}, format="json"
        )
        self.assertEqual(r.status_code, 400)
        self.assertEqual(SourceDocument.objects.count(), 0)
        self.assertEqual(IngestionRun.objects.count(), 0)

    def test_paste_same_text_twice_makes_one_document(self):
        src = reviewed_source()
        c = self.client_for(self.staff)
        with mock.patch("django_rq.get_queue"):
            for _ in range(2):
                c.post(INGEST, {"source": src.pk, "text": long_text()}, format="json")
        self.assertEqual(SourceDocument.objects.count(), 1)

    def test_dry_run_endpoint_writes_nothing(self):
        src = reviewed_source()
        c = self.client_for(self.staff)
        with mock.patch("django_rq.get_queue") as get_queue:
            r = c.post(INGEST, {"source": src.pk, "text": long_text(), "dry_run": True}, format="json")
            r2 = c.post(INGEST, {"dry_run": True}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertGreater(r.json()["report"]["chunks_created"], 0)
        self.assertEqual(r2.status_code, 200)
        get_queue.assert_not_called()
        self.assertEqual(SourceDocument.objects.count(), 0)
        self.assertEqual(SourceChunk.objects.count(), 0)
        self.assertEqual(IngestionRun.objects.count(), 0)

    def test_bad_inputs_give_400_or_404(self):
        c = self.client_for(self.staff)
        self.assertEqual(c.post(INGEST, {"text": "x"}, format="json").status_code, 400)
        self.assertEqual(c.post(INGEST, {"source": "abc"}, format="json").status_code, 400)
        self.assertEqual(c.post(INGEST, {"source": [1]}, format="json").status_code, 400)
        self.assertEqual(c.post(INGEST, {"source": 999999}, format="json").status_code, 404)
        src = reviewed_source()
        self.assertEqual(c.post(INGEST, {"source": src.pk, "text": 5}, format="json").status_code, 400)
        self.assertEqual(c.post(INGEST, {"source": src.pk, "text": "  "}, format="json").status_code, 400)

    def test_queue_down_marks_run_failed(self):
        with mock.patch("django_rq.get_queue", side_effect=RuntimeError("redis down")):
            r = self.client_for(self.staff).post(INGEST, {}, format="json")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(IngestionRun.objects.get().status, "failed")
        self.assertEqual(r.json()["error"], "RuntimeError")

    def test_job_crash_stores_class_name_only(self):
        run = IngestionRun.objects.create()
        with mock.patch("services.kb_ingest.ingest_pending", side_effect=ValueError("secret text")):
            run_ingestion_job(run.pk)
        run.refresh_from_db()
        self.assertEqual(run.status, "failed")
        self.assertEqual(run.error, "ValueError")
        self.assertNotIn("secret", str(run.report) + run.error)
