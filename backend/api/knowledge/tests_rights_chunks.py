"""P15 task 2: rights defaults, chunker, chunk storage, staff-only admin."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from api.knowledge.models import (
    KnowledgeSource, SourceChunk, SourceDocument, ingestion_allowed,
)
from services.kb_chunker import (
    RightsError, chunk_for_source, chunk_text, estimate_tokens,
)
from services.kb_ingest import store_document

DOC = (
    "# Storage\n\nIntro words here.\n\n## S3\n\n"
    + " ".join(f"Sentence number {i} is about buckets." for i in range(60))
    + "\n\n```\naws s3 ls\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n"
    "## EBS\n\nBlock storage text."
)


def _reviewed(use="grounding_only"):
    return KnowledgeSource.objects.create(
        title="Reviewed", allowed_use=use, rights_reviewed_at=timezone.now()
    )


class RightsTests(TestCase):
    def test_default_is_safest(self):
        s = KnowledgeSource.objects.create(title="New")
        self.assertEqual(s.allowed_use, "metadata_only")
        self.assertEqual(s.visibility, "internal")
        self.assertIsNone(s.rights_reviewed_at)
        self.assertFalse(ingestion_allowed(s))

    def test_unreviewed_grounding_not_allowed(self):
        s = KnowledgeSource.objects.create(title="U", allowed_use="grounding_only")
        self.assertFalse(ingestion_allowed(s))

    def test_reviewed_but_metadata_only_not_allowed(self):
        s = _reviewed("metadata_only")
        self.assertFalse(ingestion_allowed(s))

    def test_reviewed_grounding_allowed(self):
        self.assertTrue(ingestion_allowed(_reviewed()))

    def test_unknown_level_not_allowed(self):
        s = _reviewed("something_else")
        self.assertFalse(ingestion_allowed(s))


class ChunkerTests(TestCase):
    def test_deterministic(self):
        a = chunk_text(DOC, max_tokens=120)
        b = chunk_text(DOC, max_tokens=120)
        self.assertEqual(a, b)
        self.assertGreater(len(a), 2)
        self.assertEqual([c.order for c in a], list(range(len(a))))

    def test_heading_path_kept(self):
        paths = {c.heading_path for c in chunk_text(DOC, max_tokens=120)}
        self.assertIn("Storage > S3", paths)
        self.assertIn("Storage > EBS", paths)

    def test_respects_max_and_keeps_code_whole(self):
        chunks = chunk_text(DOC, max_tokens=120)
        for c in chunks:
            if "```" not in c.text and "|---|" not in c.text:
                self.assertLessEqual(c.tokens, 120)
        code = [c for c in chunks if "aws s3 ls" in c.text]
        self.assertEqual(len(code), 1)
        self.assertEqual(code[0].text.count("```"), 2)

    def test_overlap_repeats_whole_sentences(self):
        chunks = [c for c in chunk_text(DOC, max_tokens=120) if c.heading_path.endswith("S3")]
        self.assertGreater(len(chunks), 1)
        first_tail = chunks[0].text.split(". ")[-1]
        self.assertIn(first_tail.strip(), chunks[1].text)

    def test_empty(self):
        self.assertEqual(chunk_text(""), [])
        self.assertEqual(chunk_text("  \n "), [])

    def test_tokens_is_estimate(self):
        self.assertEqual(estimate_tokens("one two three"), 4)

    def test_refuses_metadata_only(self):
        s = KnowledgeSource.objects.create(title="M")
        with self.assertRaises(RightsError):
            chunk_for_source(s, DOC)

    def test_allows_reviewed(self):
        self.assertTrue(chunk_for_source(_reviewed(), DOC))


class StoreTests(TestCase):
    def test_metadata_only_stores_nothing(self):
        s = KnowledgeSource.objects.create(title="M")
        with self.assertRaises(RightsError):
            store_document(s, DOC)
        self.assertEqual(SourceDocument.objects.count(), 0)
        self.assertEqual(SourceChunk.objects.count(), 0)

    def test_idempotent(self):
        s = _reviewed()
        d1, c1 = store_document(s, DOC)
        n = SourceChunk.objects.count()
        d2, c2 = store_document(s, DOC)
        self.assertTrue(c1)
        self.assertFalse(c2)
        self.assertEqual(d1.pk, d2.pk)
        self.assertEqual(SourceChunk.objects.count(), n)
        self.assertGreater(n, 0)


class AdminAccessTests(TestCase):
    def test_chunk_admin_staff_only(self):
        User = get_user_model()
        learner = User.objects.create_user(email="l@example.com", password="x-Pass-12345")
        staff = User.objects.create_superuser(email="s@example.com", password="x-Pass-12345")
        self.client.force_login(learner)
        r = self.client.get("/admin/knowledge/sourcechunk/")
        self.assertIn(r.status_code, (302, 403, 404))
        self.client.force_login(staff)
        r = self.client.get("/admin/knowledge/sourcechunk/")
        self.assertEqual(r.status_code, 200)

    def test_api_does_not_expose_rights_fields_or_chunks(self):
        from rest_framework.test import APIClient
        User = get_user_model()
        staff = User.objects.create_user(
            email="st@example.com", password="x-Pass-12345", is_staff=True
        )
        s = _reviewed()
        store_document(s, DOC)
        c = APIClient()
        c.force_authenticate(staff)
        r = c.get("/api/v1/knowledge/sources/")
        self.assertEqual(r.status_code, 200)
        body = r.content.decode()
        self.assertNotIn("Sentence number", body)
        self.assertNotIn("rights_note", body)
