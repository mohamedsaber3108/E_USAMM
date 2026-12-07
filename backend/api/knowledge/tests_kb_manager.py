"""P15 task 11: staff-only KB manager endpoints and KnowledgeUpdateAlert."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.knowledge.models import (
    KnowledgeSource, KnowledgeUpdateAlert, SourceChunk, SourceDocument,
)

BASE = "/api/v1/knowledge/kb-manager/"
RIGHTS = BASE + "rights-queue/"
CHUNKS = BASE + "chunks/"
RETRIEVE = BASE + "test-retrieval/"
ALERTS = BASE + "alerts/"


def make_doc(title="S", text="s3 buckets store objects", n=0, **kw):
    src = KnowledgeSource.objects.create(
        title=title, allowed_use="grounding_only",
        rights_reviewed_at=timezone.now(), **kw,
    )
    doc = SourceDocument.objects.create(source=src, text=text, content_hash=f"h{title}{n}")
    return src, doc


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.learner = User.objects.create_user(email="m_learner@example.com", password="x-Pass-12345")
        cls.staff = User.objects.create_user(
            email="m_staff@example.com", password="x-Pass-12345", is_staff=True
        )

    def client_for(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c


class PermissionMatrixTests(Base):
    def urls(self):
        src, doc = make_doc()
        alert = KnowledgeUpdateAlert.objects.create(source=src)
        return [
            ("get", RIGHTS), ("get", f"{CHUNKS}?document={doc.pk}"),
            ("get", f"{RETRIEVE}?q=buckets"), ("get", ALERTS),
            ("post", f"{ALERTS}{alert.pk}/status/"),
        ]

    def test_anonymous_and_learner_are_refused(self):
        for who in (None, self.learner):
            for method, url in self.urls():
                with self.subTest(who=who, url=url):
                    c = self.client_for(who)
                    r = c.post(url, {"status": "resolved"}) if method == "post" else c.get(url)
                    self.assertIn(r.status_code, (401, 403))

    def test_staff_is_allowed(self):
        c = self.client_for(self.staff)
        for method, url in self.urls():
            with self.subTest(url=url):
                if method == "post":
                    r = c.post(url, {"status": "acknowledged"}, format="json")
                else:
                    r = c.get(url)
                self.assertEqual(r.status_code, 200)


class RightsQueueTests(Base):
    def setUp(self):
        KnowledgeSource.objects.all().delete()  # drop migration-seeded sources

    def test_only_unreviewed_active_sources(self):
        KnowledgeSource.objects.create(title="Pending")
        KnowledgeSource.objects.create(title="Off", is_active=False)
        make_doc("Reviewed")
        r = self.client_for(self.staff).get(RIGHTS).json()
        self.assertEqual([s["title"] for s in r["results"]], ["Pending"])
        self.assertEqual(r["count"], 1)

    def test_empty_queue(self):
        r = self.client_for(self.staff).get(RIGHTS).json()
        self.assertEqual(r["results"], [])
        self.assertEqual(r["count"], 0)

    def test_review_removes_from_queue(self):
        s = KnowledgeSource.objects.create(title="P", allowed_use="grounding_only")
        s.mark_rights_reviewed(self.staff)
        self.assertEqual(self.client_for(self.staff).get(RIGHTS).json()["count"], 0)


class ChunkPreviewTests(Base):
    def setUp(self):
        _, self.doc = make_doc()
        for i in range(5):
            SourceChunk.objects.create(
                document=self.doc, order=i, text=f"chunk {i}", checksum=f"c{i}"
            )

    def get(self, qs):
        return self.client_for(self.staff).get(f"{CHUNKS}?{qs}")

    def test_pages(self):
        r = self.get(f"document={self.doc.pk}&page_size=2&page=2").json()
        self.assertEqual([c["order"] for c in r["results"]], [2, 3])
        self.assertEqual((r["count"], r["num_pages"], r["page"]), (5, 3, 2))

    def test_last_page_and_page_too_high(self):
        r = self.get(f"document={self.doc.pk}&page_size=2&page=99").json()
        self.assertEqual([c["order"] for c in r["results"]], [4])

    def test_bad_inputs(self):
        self.assertEqual(self.get("").status_code, 400)
        self.assertEqual(self.get("document=abc").status_code, 400)
        r = self.get(f"document={self.doc.pk}&page=abc&page_size=-5").json()
        self.assertEqual(r["page"], 1)
        self.assertEqual(r["page_size"], 1)
        r = self.get(f"document={self.doc.pk}&page_size=100000").json()
        self.assertEqual(r["page_size"], 100)

    def test_unknown_document_is_empty(self):
        r = self.get("document=999999").json()
        self.assertEqual(r["results"], [])

    def test_reviewed_source_returns_text(self):
        r = self.get(f"document={self.doc.pk}").json()
        self.assertFalse(r["text_withheld"])
        self.assertEqual(r["results"][0]["text"], "chunk 0")

    def assert_metadata_only(self):
        r = self.get(f"document={self.doc.pk}").json()
        self.assertTrue(r["text_withheld"])
        self.assertEqual(r["count"], 5)
        self.assertEqual(len(r["results"]), 5)
        for item in r["results"]:
            self.assertNotIn("text", item)
            self.assertIn("order", item)

    def test_unreviewed_source_withholds_text(self):
        KnowledgeSource.objects.filter(pk=self.doc.source_id).update(rights_reviewed_at=None)
        self.assert_metadata_only()

    def test_metadata_only_use_withholds_text(self):
        KnowledgeSource.objects.filter(pk=self.doc.source_id).update(
            allowed_use="metadata_only")
        self.assert_metadata_only()

    def test_metadata_only_visibility_withholds_text(self):
        KnowledgeSource.objects.filter(pk=self.doc.source_id).update(
            visibility="metadata_only")
        self.assert_metadata_only()

    def test_revoked_source_withholds_text(self):
        KnowledgeSource.objects.filter(pk=self.doc.source_id).update(
            ingestion_revoked_at=timezone.now())
        self.assert_metadata_only()


class TestRetrievalTests(Base):
    def get(self, qs):
        return self.client_for(self.staff).get(f"{RETRIEVE}?{qs}")

    def test_ranked_ids_and_scores_no_text(self):
        _, d1 = make_doc("A", "s3 buckets store objects", 1)
        _, d2 = make_doc("B", "nothing relevant here", 2)
        c1 = SourceChunk.objects.create(document=d1, order=0, text="s3 buckets store objects", checksum="a")
        SourceChunk.objects.create(document=d2, order=0, text="nothing relevant here", checksum="b")
        r = self.get("q=buckets").json()
        self.assertEqual([x["chunk_id"] for x in r["results"]], [c1.pk])
        self.assertGreater(r["results"][0]["score"], 0)
        self.assertNotIn("text", r["results"][0])

    def test_empty_results(self):
        r = self.get("q=kubernetes").json()
        self.assertEqual(r["results"], [])

    def test_missing_or_blank_query(self):
        self.assertEqual(self.get("").status_code, 400)
        self.assertEqual(self.get("q=%20%20").status_code, 400)

    def test_odd_inputs_do_not_crash(self):
        for qs in ("q=!!!", "q=a", "q=buckets&limit=abc", "q=buckets&limit=-1",
                   "q=buckets&limit=99999", "q=" + "x" * 5000):
            with self.subTest(qs=qs):
                self.assertEqual(self.get(qs).status_code, 200)

    def test_unreviewed_source_chunks_are_not_returned(self):
        src, doc = make_doc("C", "buckets", 3)
        SourceChunk.objects.create(document=doc, order=0, text="buckets", checksum="z")
        KnowledgeSource.objects.filter(pk=src.pk).update(rights_reviewed_at=None)
        self.assertEqual(self.get("q=buckets").json()["results"], [])


class UpdateAlertTests(Base):
    def setUp(self):
        self.src, _ = make_doc()

    def test_new_hash_for_same_source_creates_alert(self):
        self.assertEqual(KnowledgeUpdateAlert.objects.count(), 0)
        SourceDocument.objects.create(source=self.src, text="v2", content_hash="other")
        a = KnowledgeUpdateAlert.objects.get()
        self.assertEqual((a.source_id, a.kind, a.status), (self.src.pk, "content_changed", "open"))

    def test_bad_bodies_give_400(self):
        a = KnowledgeUpdateAlert.objects.create(source=self.src)
        c = self.client_for(self.staff)
        url = f"{ALERTS}{a.pk}/status/"
        for body in ([1, 2], "resolved", 5, None, {"status": 5}, {"status": ["resolved"]},
                     {"status": None}, {"status": {"x": 1}}, {"status": "nope"}):
            with self.subTest(body=body):
                r = c.post(url, body, format="json")
                self.assertEqual(r.status_code, 400)
        a.refresh_from_db()
        self.assertEqual(a.status, "open")

    def test_acknowledge_stores_user(self):
        a = KnowledgeUpdateAlert.objects.create(source=self.src)
        r = self.client_for(self.staff).post(
            f"{ALERTS}{a.pk}/status/", {"status": "acknowledged"}, format="json")
        self.assertEqual(r.json()["acknowledged_by"], self.staff.pk)
        a.refresh_from_db()
        self.assertEqual(a.acknowledged_by_id, self.staff.pk)

    def test_same_hash_creates_no_alert(self):
        from services.kb_ingest import store_document
        src = KnowledgeSource.objects.create(
            title="Same", allowed_use="grounding_only", rights_reviewed_at=timezone.now())
        store_document(src, "first text")
        store_document(src, "first text")
        self.assertEqual(KnowledgeUpdateAlert.objects.filter(source=src).count(), 0)
        store_document(src, "second text")
        self.assertEqual(KnowledgeUpdateAlert.objects.filter(source=src).count(), 1)

    def test_alert_failure_rolls_back_document_save(self):
        from unittest import mock
        before = SourceDocument.objects.filter(source=self.src).count()
        with mock.patch.object(
            KnowledgeUpdateAlert.objects, "create", side_effect=RuntimeError("boom")
        ):
            with self.assertRaises(RuntimeError):
                SourceDocument.objects.create(source=self.src, text="v3", content_hash="v3h")
        self.assertEqual(SourceDocument.objects.filter(source=self.src).count(), before)
        self.assertEqual(KnowledgeUpdateAlert.objects.count(), 0)

    def test_status_moves(self):
        a = KnowledgeUpdateAlert.objects.create(source=self.src)
        a.move_to("acknowledged", self.staff)
        self.assertEqual(a.status, "acknowledged")
        self.assertIsNone(a.resolved_by)
        a.move_to("resolved", self.staff)
        self.assertEqual((a.status, a.resolved_by_id), ("resolved", self.staff.pk))
        self.assertIsNotNone(a.resolved_at)

    def test_illegal_moves(self):
        a = KnowledgeUpdateAlert.objects.create(source=self.src)
        for bad in ("open", "bogus", None, ""):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                a.move_to(bad)
        a.move_to("resolved", self.staff)
        with self.assertRaises(ValueError):
            a.move_to("acknowledged")

    def test_endpoint_move_and_errors(self):
        a = KnowledgeUpdateAlert.objects.create(source=self.src)
        c = self.client_for(self.staff)
        url = f"{ALERTS}{a.pk}/status/"
        self.assertEqual(c.post(url, {"status": "bogus"}, format="json").status_code, 400)
        self.assertEqual(c.post(url, {}, format="json").status_code, 400)
        self.assertEqual(c.post(f"{ALERTS}99999/status/", {"status": "resolved"}, format="json").status_code, 404)
        r = c.post(url, {"status": "resolved"}, format="json")
        self.assertEqual(r.json()["status"], "resolved")
        self.assertEqual(c.post(url, {"status": "acknowledged"}, format="json").status_code, 400)

    def test_list_filter_by_status(self):
        a = KnowledgeUpdateAlert.objects.create(source=self.src)
        KnowledgeUpdateAlert.objects.create(source=self.src, status="resolved")
        c = self.client_for(self.staff)
        self.assertEqual(c.get(ALERTS).json()["count"], 2)
        r = c.get(ALERTS + "?status=open").json()
        self.assertEqual([x["id"] for x in r["results"]], [a.pk])
        self.assertEqual(c.get(ALERTS + "?status=junk").json()["count"], 2)
