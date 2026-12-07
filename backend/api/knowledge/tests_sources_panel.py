"""P15-S2-T04: learner sources panel (citations for a card or course)."""
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.knowledge.models import ContentCitation, KnowledgeSource

URL = "/api/v1/knowledge/citations/for-content/"


class SourcesPanelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ct = ContentType.objects.get_for_model(KnowledgeSource)
        cls.meta = KnowledgeSource.objects.create(
            title="Meta only", url="https://example.com/m", visibility="internal",
            allowed_use="metadata_only",
        )
        cls.quotable = KnowledgeSource.objects.create(
            title="Quotable", title_ar="قابل للاقتباس", url="https://example.com/q",
            visibility="citable", allowed_use="quote_with_attribution",
        )
        cls.revoked = KnowledgeSource.objects.create(
            title="Revoked", visibility="citable", allowed_use="quote_with_attribution",
            ingestion_revoked_at=timezone.now(),
        )
        for src in (cls.meta, cls.quotable, cls.revoked):
            ContentCitation.objects.create(
                source=src, content_type=cls.ct, object_id=7,
                quote=f"text of {src.title}", page_or_section="p1",
            )
        cls.staff = get_user_model().objects.create_user(
            email="sp_staff@example.com", password="x-Pass-12345", is_staff=True)

    def _get(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c.get(URL, {"content_type": self.ct.id, "object_id": 7})

    def _rows(self, resp):
        data = resp.json()
        rows = data["results"] if isinstance(data, dict) else data
        return {r["source_title"]: r for r in rows}

    def test_flag_on_shows_citations_without_restricted_text(self):
        rows = self._rows(self._get())
        self.assertEqual(set(rows), {"Meta only", "Quotable", "Revoked"})
        self.assertEqual(rows["Meta only"]["quote"], "")
        self.assertEqual(rows["Revoked"]["quote"], "")
        self.assertEqual(rows["Quotable"]["quote"], "text of Quotable")
        self.assertEqual(rows["Quotable"]["source_title_ar"], "قابل للاقتباس")

    def test_link_only_for_citable_or_public(self):
        rows = self._rows(self._get())
        self.assertEqual(rows["Meta only"]["source_url"], "")
        self.assertEqual(rows["Quotable"]["source_url"], "https://example.com/q")

    def test_no_internal_fields_for_learners(self):
        row = self._get().json()
        row = (row["results"] if isinstance(row, dict) else row)[0]
        for f in ("license", "allowed_use", "visibility", "created_at", "rights_note"):
            self.assertNotIn(f, row)

    @override_settings(KB_SOURCES_PANEL_ENABLED=False)
    def test_kill_switch_off_empties_learner_panel(self):
        data = self._get().json()
        self.assertEqual(data["results"] if isinstance(data, dict) else data, [])

    @override_settings(KB_SOURCES_PANEL_ENABLED=False)
    def test_kill_switch_does_not_affect_staff(self):
        self.assertEqual(len(self._rows(self._get(self.staff))), 3)

    def test_staff_still_see_stored_text(self):
        rows = self._rows(self._get(self.staff))
        self.assertEqual(rows["Meta only"]["quote"], "text of Meta only")
