"""P15: knowledge sources API is staff only unless KB_PUBLIC_LIBRARY_ENABLED is on."""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from django.contrib.contenttypes.models import ContentType

from api.knowledge.models import (
    ContentCitation, KnowledgeSource, SourceCollection, SourceTag,
)

LIST_URL = "/api/v1/knowledge/sources/"
INTERNAL = {"license", "is_active", "created_at", "updated_at", "citation_count"}


class PublicLibraryFlagTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.learner = User.objects.create_user(
            email="kb_learner@example.com", password="x-Pass-12345"
        )
        cls.staff = User.objects.create_user(
            email="kb_staff@example.com", password="x-Pass-12345",
            is_staff=True,
        )
        cls.live = KnowledgeSource.objects.create(
            title="Live source", license="CC BY 4.0", is_active=True
        )
        cls.hidden = KnowledgeSource.objects.create(
            title="Unpublished source", license="internal", is_active=False
        )

    def _client(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=False)
    def test_flag_off_blocks_anonymous_and_learner(self):
        for user in (None, self.learner):
            c = self._client(user)
            r = c.get(LIST_URL)
            self.assertIn(r.status_code, (401, 403, 404))
            self.assertNotIn("Live source", r.content.decode())
            self.assertIn(
                c.get(f"{LIST_URL}{self.live.pk}/").status_code, (401, 403, 404)
            )

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=False)
    def test_flag_off_staff_can_read(self):
        c = self._client(self.staff)
        self.assertEqual(c.get(LIST_URL).status_code, 200)
        r = c.get(f"{LIST_URL}{self.live.pk}/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("license", r.json())

    def test_default_is_off(self):
        from django.conf import settings

        self.assertFalse(settings.KB_PUBLIC_LIBRARY_ENABLED)

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=True)
    def test_flag_on_public_gets_published_only_without_internal_fields(self):
        r = self._client().get(LIST_URL, {"search": "source"})
        self.assertEqual(r.status_code, 200)
        data = r.json()
        rows = data["results"] if isinstance(data, dict) else data
        titles = [x["title"] for x in rows]  # migration seeds add more rows
        self.assertIn("Live source", titles)
        self.assertNotIn("Unpublished source", titles)
        rows = [x for x in rows if x["title"] == "Live source"]
        self.assertFalse(INTERNAL & set(rows[0]))
        d = self._client().get(f"{LIST_URL}{self.live.pk}/")
        self.assertEqual(d.status_code, 200)
        self.assertFalse(INTERNAL & set(d.json()))
        self.assertEqual(
            self._client().get(f"{LIST_URL}{self.hidden.pk}/").status_code, 404
        )

    # --- PR 137 round 2: no sources through collections, tags, citations ---

    def _collection(self):
        col = SourceCollection.objects.create(title="Col", slug="kb-col-r2")
        self.live.collection = col
        self.live.save()
        self.hidden.collection = col
        self.hidden.save()
        return col

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=False)
    def test_flag_off_collection_detail_has_no_source_data(self):
        col = self._collection()
        r = self._client().get(f"/api/v1/knowledge/collections/{col.pk}/")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["sources"], [])
        self.assertEqual(body["source_count"], 0)
        self.assertNotIn("Live source", r.content.decode())
        self.assertNotIn("CC BY 4.0", r.content.decode())

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=True)
    def test_flag_on_collection_detail_active_public_fields_only(self):
        col = self._collection()
        body = self._client().get(f"/api/v1/knowledge/collections/{col.pk}/").json()
        self.assertEqual([s["title"] for s in body["sources"]], ["Live source"])
        self.assertFalse(INTERNAL & set(body["sources"][0]))
        self.assertEqual(body["source_count"], 1)

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=False)
    def test_staff_collection_detail_keeps_full_sources(self):
        col = self._collection()
        body = self._client(self.staff).get(
            f"/api/v1/knowledge/collections/{col.pk}/"
        ).json()
        self.assertTrue(body["sources"])
        self.assertIn("license", body["sources"][0])

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=True)
    def test_inactive_hidden_from_non_staff_visible_to_staff(self):
        url = f"{LIST_URL}{self.hidden.pk}/"
        self.assertEqual(self._client(self.learner).get(url).status_code, 404)
        self.assertEqual(self._client(self.staff).get(url).status_code, 200)

    def test_tags_expose_only_name_fields(self):
        SourceTag.objects.create(name="T", slug="kb-t-r2")
        rows = self._client().get("/api/v1/knowledge/tags/").json()
        rows = rows["results"] if isinstance(rows, dict) else rows
        for row in rows:
            self.assertEqual(set(row), {"id", "name", "name_ar", "slug"})

    def test_for_content_hides_citations_of_inactive_sources(self):
        ct = ContentType.objects.get_for_model(KnowledgeSource)
        ContentCitation.objects.create(
            source=self.live, content_type=ct, object_id=1, quote="q1")
        ContentCitation.objects.create(
            source=self.hidden, content_type=ct, object_id=1, quote="q2")
        url = "/api/v1/knowledge/citations/for-content/"
        params = {"content_type": ct.id, "object_id": 1}
        rows = self._client().get(url, params).json()
        rows = rows["results"] if isinstance(rows, dict) else rows
        self.assertEqual([r["source_title"] for r in rows], ["Live source"])
        staff_rows = self._client(self.staff).get(url, params).json()
        staff_rows = staff_rows["results"] if isinstance(staff_rows, dict) else staff_rows
        self.assertEqual(len(staff_rows), 2)

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=True)
    def test_flag_on_does_not_open_writes(self):
        r = self._client().post(LIST_URL, {"title": "x"}, format="json")
        self.assertIn(r.status_code, (401, 403))
        r = self._client(self.learner).post(LIST_URL, {"title": "x"}, format="json")
        self.assertEqual(r.status_code, 403)
