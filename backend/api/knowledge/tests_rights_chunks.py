"""P15 task 2: rights defaults, chunker, chunk storage, staff-only admin."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from api.knowledge.models import (
    KnowledgeSource, SourceChunk, SourceDocument, ingestion_allowed,
)
from services.kb_chunker import (
    MAX_DOC_CHARS, ChunkInputError, RightsError, chunk_for_source, chunk_text,
    estimate_tokens,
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


class ChunkLimitTests(TestCase):
    def _all_within(self, text, max_tokens=120):
        chunks = chunk_text(text, max_tokens=max_tokens)
        self.assertTrue(chunks)
        for c in chunks:
            self.assertLessEqual(c.tokens, max_tokens)
            self.assertLessEqual(len(c.heading_path), 500)
        return chunks

    def test_arabic_text(self):
        text = "# مقدمة\n\n" + " ".join(f"هذه الجملة رقم {i} عن التخزين؟" for i in range(80))
        chunks = self._all_within(text)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(chunks[0].heading_path, "مقدمة")

    def test_crlf_same_as_lf(self):
        lf = chunk_text(DOC, max_tokens=120)
        crlf = chunk_text(DOC.replace("\n", "\r\n"), max_tokens=120)
        self.assertEqual(lf, crlf)

    def test_unclosed_fence_is_split(self):
        text = "# T\n\n```\n" + "\n".join(f"line {i} of code here" for i in range(400))
        chunks = self._all_within(text)
        self.assertGreater(len(chunks), 1)

    def test_very_long_heading_is_capped(self):
        text = "# " + "H" * 3000 + "\n\nBody text."
        chunks = self._all_within(text)
        self.assertEqual(len(chunks[0].heading_path), 500)

    def test_long_heading_stores_and_title_truncated(self):
        s = _reviewed()
        doc, _ = store_document(s, "# " + "H" * 3000 + "\n\nBody.", title="T" * 900)
        self.assertEqual(len(doc.title), 300)
        self.assertEqual(SourceChunk.objects.filter(document=doc).count(), 1)

    def test_no_space_text_is_hard_split(self):
        self._all_within("x" * 20000)

    def test_one_huge_sentence_is_hard_split(self):
        self._all_within(" ".join(["word"] * 2000))

    def test_chunk_never_exceeds_max_after_overlap(self):
        para = " ".join(f"Sentence {i} has a few words." for i in range(25)) + "."
        text = "\n\n".join([para] * 12)
        self._all_within(text, max_tokens=150)

    def test_empty_and_huge_refused(self):
        s = _reviewed()
        for bad in ("", "   \n\t "):
            with self.assertRaises(ChunkInputError):
                store_document(s, bad)
        with self.assertRaises(ChunkInputError):
            store_document(s, "a " * (MAX_DOC_CHARS // 2 + 1))
        self.assertEqual(SourceDocument.objects.count(), 0)


class RevokeTests(TestCase):
    def test_document_save_refused_for_metadata_only(self):
        s = KnowledgeSource.objects.create(title="M")
        with self.assertRaises(RightsError):
            SourceDocument.objects.create(source=s, text="x", content_hash="h")

    def test_changing_allowed_use_clears_stamp(self):
        s = _reviewed()
        s.rights_reviewed_by = get_user_model().objects.create_user(
            email="rv@example.com", password="x-Pass-12345"
        )
        s.save()
        s.allowed_use = "quote_with_attribution"
        s.save()
        s.refresh_from_db()
        self.assertIsNone(s.rights_reviewed_at)
        self.assertIsNone(s.rights_reviewed_by)
        self.assertFalse(ingestion_allowed(s))

    def test_revoke_after_store_keeps_rows_but_readers_skip(self):
        s = _reviewed()
        doc, _ = store_document(s, DOC)
        n = SourceChunk.objects.count()
        self.assertEqual(SourceChunk.objects.active().count(), n)
        self.assertEqual(SourceDocument.objects.active().count(), 1)
        s.allowed_use = "metadata_only"
        s.save()
        s.refresh_from_db()
        self.assertIsNotNone(s.ingestion_revoked_at)
        self.assertEqual(SourceChunk.objects.count(), n)  # nothing deleted
        self.assertEqual(SourceDocument.objects.count(), 1)
        self.assertEqual(SourceChunk.objects.active().count(), 0)
        self.assertEqual(SourceDocument.objects.active().count(), 0)
        with self.assertRaises(RightsError):
            store_document(s, DOC)

    def test_active_filter_also_checks_source_not_just_flag(self):
        s = _reviewed()
        store_document(s, DOC)
        KnowledgeSource.objects.filter(pk=s.pk).update(allowed_use="metadata_only")
        self.assertEqual(SourceChunk.objects.active().count(), 0)
        self.assertEqual(SourceDocument.objects.active().count(), 0)

    def test_review_again_switches_text_back_on(self):
        s = _reviewed()
        store_document(s, DOC)
        s.allowed_use = "redistributable"
        s.save()
        self.assertEqual(SourceChunk.objects.active().count(), 0)
        user = get_user_model().objects.create_user(email="r2@example.com", password="x-Pass-12345")
        s.mark_rights_reviewed(user)
        s.refresh_from_db()
        self.assertEqual(s.rights_reviewed_by, user)
        self.assertIsNone(s.ingestion_revoked_at)
        self.assertGreater(SourceChunk.objects.active().count(), 0)

    def test_metadata_only_cannot_be_marked_reviewed(self):
        s = KnowledgeSource.objects.create(title="M")
        user = get_user_model().objects.create_user(email="r3@example.com", password="x-Pass-12345")
        with self.assertRaises(RightsError):
            s.mark_rights_reviewed(user)


class AdminLockTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_superuser(
            email="adm@example.com", password="x-Pass-12345"
        )
        self.client.force_login(self.staff)

    def test_no_add_for_documents_and_chunks(self):
        for model in ("sourcedocument", "sourcechunk"):
            r = self.client.get(f"/django-admin/knowledge/{model}/add/")
            self.assertEqual(r.status_code, 403, model)

    def test_stamp_fields_are_read_only(self):
        from django.contrib import admin as dj_admin
        ma = dj_admin.site._registry[KnowledgeSource]
        for f in ("rights_reviewed_by", "rights_reviewed_at", "ingestion_revoked_at"):
            self.assertIn(f, ma.readonly_fields)
        for model in (SourceDocument, SourceChunk):
            self.assertIn("text", dj_admin.site._registry[model].readonly_fields)

    def test_admin_action_stamps_request_user(self):
        s = KnowledgeSource.objects.create(title="A", allowed_use="grounding_only")
        r = self.client.post(
            "/django-admin/knowledge/knowledgesource/",
            {"action": "mark_rights_reviewed", "_selected_action": [s.pk]},
        )
        self.assertIn(r.status_code, (200, 302))
        s.refresh_from_db()
        self.assertEqual(s.rights_reviewed_by, self.staff)
        self.assertIsNotNone(s.rights_reviewed_at)


class PublicApiRightsFieldsTests(TestCase):
    HIDDEN = (
        "allowed_use", "license_url", "rights_note", "vendor", "doc_version",
        "rights_reviewed_by", "rights_reviewed_at", "ingestion_revoked_at",
        "documents", "chunks",
    )

    def test_public_list_and_detail_have_no_rights_fields(self):
        from django.test import override_settings
        from rest_framework.test import APIClient
        s = _reviewed()
        s.rights_note = "SECRET-NOTE"
        s.vendor = "SECRET-VENDOR"
        s.save()
        store_document(s, DOC)
        learner = get_user_model().objects.create_user(
            email="pl@example.com", password="x-Pass-12345"
        )
        with override_settings(KB_PUBLIC_LIBRARY_ENABLED=True):
            for user in (None, learner):
                c = APIClient()
                if user:
                    c.force_authenticate(user)
                lst = c.get("/api/v1/knowledge/sources/", {"search": "Reviewed"})
                det = c.get(f"/api/v1/knowledge/sources/{s.pk}/")
                self.assertEqual(lst.status_code, 200)
                self.assertEqual(det.status_code, 200)
                for r in (lst, det):
                    body = r.content.decode()
                    for word in self.HIDDEN + ("SECRET-NOTE", "SECRET-VENDOR", "Sentence number"):
                        self.assertNotIn(word, body)


class AdminAccessTests(TestCase):
    def test_chunk_admin_staff_only(self):
        User = get_user_model()
        learner = User.objects.create_user(email="l@example.com", password="x-Pass-12345")
        staff = User.objects.create_superuser(email="s@example.com", password="x-Pass-12345")
        self.client.force_login(learner)
        r = self.client.get("/django-admin/knowledge/sourcechunk/")
        self.assertIn(r.status_code, (302, 403, 404))
        self.client.force_login(staff)
        r = self.client.get("/django-admin/knowledge/sourcechunk/")
        self.assertEqual(r.status_code, 200)

    def test_api_does_not_expose_chunks_to_staff(self):
        # P15 T2: staff now see rights fields (tests_rights_api); chunk text stays hidden.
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
