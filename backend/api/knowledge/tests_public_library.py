"""P15: knowledge sources API is staff only unless KB_PUBLIC_LIBRARY_ENABLED is on."""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.knowledge.models import KnowledgeSource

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
            self.assertIn(c.get(LIST_URL).status_code, (401, 403, 404))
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

    @override_settings(KB_PUBLIC_LIBRARY_ENABLED=True)
    def test_flag_on_does_not_open_writes(self):
        r = self._client().post(LIST_URL, {"title": "x"}, format="json")
        self.assertIn(r.status_code, (401, 403))
        r = self._client(self.learner).post(LIST_URL, {"title": "x"}, format="json")
        self.assertEqual(r.status_code, 403)
