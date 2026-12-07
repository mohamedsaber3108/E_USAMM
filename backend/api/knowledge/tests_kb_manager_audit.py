"""P15-S2-T05: staff chunk text and test retrieval are audited; text has a kill switch."""
from django.test import override_settings

from api.core.models import AdminAuditLog
from api.knowledge.models import SourceChunk
from api.knowledge.tests_kb_manager import CHUNKS, RETRIEVE, Base, make_doc


class KbManagerAuditTests(Base):
    def setUp(self):
        _, self.doc = make_doc("Aud", "s3 buckets store objects", 9)
        SourceChunk.objects.create(
            document=self.doc, order=0, text="s3 buckets store objects", checksum="aud0")

    def test_text_view_writes_an_audit_row(self):
        r = self.client_for(self.staff).get(f"{CHUNKS}?document={self.doc.pk}")
        self.assertEqual(r.status_code, 200)
        row = AdminAuditLog.objects.get(action="view_chunks")
        self.assertEqual(row.user, self.staff)
        self.assertEqual(str(row.object_id), str(self.doc.pk))

    def test_withheld_text_writes_no_audit_row(self):
        self.doc.source.__class__.objects.filter(pk=self.doc.source_id).update(rights_reviewed_at=None)
        self.client_for(self.staff).get(f"{CHUNKS}?document={self.doc.pk}")
        self.assertFalse(AdminAuditLog.objects.filter(action="view_chunks").exists())

    def test_test_retrieval_writes_an_audit_row(self):
        self.client_for(self.staff).get(f"{RETRIEVE}?q=buckets")
        row = AdminAuditLog.objects.get(action="test_retrieval")
        self.assertEqual(row.user, self.staff)

    def test_learner_is_refused_and_not_audited(self):
        self.client_for(self.learner).get(f"{RETRIEVE}?q=buckets")
        self.assertFalse(AdminAuditLog.objects.filter(action="test_retrieval").exists())

    @override_settings(KB_CHUNK_TEXT_PREVIEW_ENABLED=True)
    def test_switch_on_shows_text(self):
        r = self.client_for(self.staff).get(f"{CHUNKS}?document={self.doc.pk}").json()
        self.assertFalse(r["text_withheld"])
        self.assertIn("text", r["results"][0])

    @override_settings(KB_CHUNK_TEXT_PREVIEW_ENABLED=False)
    def test_switch_off_withholds_text_and_audit(self):
        r = self.client_for(self.staff).get(f"{CHUNKS}?document={self.doc.pk}").json()
        self.assertTrue(r["text_withheld"])
        self.assertNotIn("text", r["results"][0])
        self.assertFalse(AdminAuditLog.objects.filter(action="view_chunks").exists())
