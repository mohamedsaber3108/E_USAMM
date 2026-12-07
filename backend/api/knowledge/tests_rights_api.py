"""P15 T2: rights in serializers, staff write path with audit, no private notes in public."""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.knowledge.models import KnowledgeSource, SourceChunk, SourceDocument

SOURCES = "/api/v1/knowledge/sources/"
SECRET = "PRIVATE-RIGHTS-NOTE-xyz"


class RightsApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.learner = User.objects.create_user(email="r_learner@example.com", password="x-Pass-12345")
        cls.staff = User.objects.create_user(
            email="r_staff@example.com", password="x-Pass-12345", is_staff=True
        )

    def setUp(self):
        self.src = KnowledgeSource.objects.create(
            title="Rights source", rights_note=SECRET, vendor="AWS",
            license_url="https://example.org/license",
        )

    def client_for(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c

    def url(self):
        return f"{SOURCES}{self.src.pk}/rights/"

    def test_staff_detail_and_list_show_rights(self):
        c = self.client_for(self.staff)
        d = c.get(f"{SOURCES}{self.src.pk}/").json()
        self.assertEqual(d["allowed_use"], "metadata_only")
        self.assertEqual(d["visibility"], "internal")
        self.assertEqual(d["rights_note"], SECRET)
        rows = c.get(SOURCES, {"search": "Rights source"}).json()
        rows = rows["results"] if isinstance(rows, dict) else rows
        mine = [r for r in rows if r["id"] == self.src.pk][0]
        self.assertEqual(mine["vendor"], "AWS")

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=True)
    def test_public_responses_never_show_private_rights(self):
        for who in (None, self.learner):
            c = self.client_for(who)
            for resp in (c.get(f"{SOURCES}{self.src.pk}/"), c.get(SOURCES)):
                self.assertEqual(resp.status_code, 200)
                body = resp.content.decode()
                self.assertNotIn(SECRET, body)
                for key in ("rights_note", "allowed_use", "rights_reviewed", "ingestion_revoked_at", "license_url", "vendor"):
                    self.assertNotIn(key, body)

    def test_non_staff_cannot_write_rights(self):
        for who in (None, self.learner):
            r = self.client_for(who).patch(self.url(), {"allowed_use": "redistributable"}, format="json")
            self.assertIn(r.status_code, (401, 403))
        self.src.refresh_from_db()
        self.assertEqual(self.src.allowed_use, "metadata_only")
        self.assertEqual(AdminAuditLog.objects.filter(model_name="KnowledgeSource").count(), 0)

    def test_staff_write_creates_audit_row(self):
        r = self.client_for(self.staff).patch(
            self.url(), {"allowed_use": "grounding_only", "rights_note": "ok"}, format="json"
        )
        self.assertEqual(r.status_code, 200)
        self.src.refresh_from_db()
        self.assertEqual(self.src.allowed_use, "grounding_only")
        row = AdminAuditLog.objects.get(model_name="KnowledgeSource", object_id=str(self.src.pk))
        self.assertEqual(row.user, self.staff)
        self.assertEqual(row.changes["allowed_use"], {"old": "metadata_only", "new": "grounding_only"})

    def test_bad_choice_is_400_and_writes_nothing(self):
        r = self.client_for(self.staff).patch(self.url(), {"allowed_use": "anything"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="KnowledgeSource").count(), 0)

    def test_review_stamp_uses_calling_admin_and_ignores_client_fields(self):
        c = self.client_for(self.staff)
        c.patch(self.url(), {"allowed_use": "grounding_only"}, format="json")
        r = c.patch(
            self.url(),
            {"reviewed": True, "rights_reviewed_by": self.learner.pk}, format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.src.refresh_from_db()
        self.assertEqual(self.src.rights_reviewed_by, self.staff)
        self.assertIsNotNone(self.src.rights_reviewed_at)

    def test_review_of_metadata_only_is_refused_and_not_audited(self):
        r = self.client_for(self.staff).patch(self.url(), {"reviewed": True}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="KnowledgeSource").count(), 0)

    def test_lowering_use_clears_review_and_switches_off_text(self):
        c = self.client_for(self.staff)
        c.patch(self.url(), {"allowed_use": "grounding_only", "reviewed": True}, format="json")
        self.src.refresh_from_db()
        doc = SourceDocument.objects.create(source=self.src, text="t", content_hash="h-rights")
        chunk = SourceChunk.objects.create(document=doc, order=0, text="t", checksum="c1")
        c.patch(self.url(), {"allowed_use": "metadata_only"}, format="json")
        self.src.refresh_from_db()
        chunk.refresh_from_db()
        self.assertIsNone(self.src.rights_reviewed_at)
        self.assertFalse(chunk.is_active)

    def test_no_change_writes_no_audit_row(self):
        r = self.client_for(self.staff).patch(self.url(), {"vendor": "AWS"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="KnowledgeSource").count(), 0)
