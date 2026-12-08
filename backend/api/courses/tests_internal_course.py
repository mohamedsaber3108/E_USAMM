"""RQ-040 / P21-A1-T2: Course.is_internal hides a course from public lists, search, feeds and the sitemap."""
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, Domain
from api.users.models import User
from sitemaps import CourseSitemap


class InternalCourseHiddenTests(TestCase):
    def setUp(self):
        cache.clear()
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password="Str0ng-Test-Pass!42")
        make = lambda slug, internal: Course.objects.create(  # noqa: E731
            title=f"Zebra {slug}", slug=slug, description="zebra course", category=cat,
            difficulty="beginner", duration_hours=1, instructor=teacher, status="published",
            is_internal=internal,
        )
        self.public = make("zebra-public", False)
        self.internal = make("zebra-internal", True)
        self.client = APIClient()

    def test_default_is_false(self):
        self.assertFalse(Course._meta.get_field("is_internal").default)
        self.assertFalse(self.public.is_internal)

    def _slugs(self, data):
        rows = data["results"] if isinstance(data, dict) and "results" in data else data
        return {r["slug"] for r in rows}

    def test_catalog_list_hides_it(self):
        r = self.client.get("/api/v1/courses/?search=zebra")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._slugs(r.json()), {"zebra-public"})

    def test_catalog_detail_is_404(self):
        self.assertEqual(self.client.get("/api/v1/courses/zebra-public/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/courses/zebra-internal/").status_code, 404)

    def test_global_search_hides_it(self):
        r = self.client.get("/api/v1/search/?q=zebra&type=courses")
        self.assertEqual(r.status_code, 200)
        text = r.content.decode()
        self.assertIn("zebra-public", text)
        self.assertNotIn("zebra-internal", text)

    def test_sitemap_hides_it(self):
        slugs = {c.slug for c in CourseSitemap().items()}
        self.assertEqual(slugs, {"zebra-public"})

    def test_rss_and_json_ld_hide_it(self):
        # The router's slug route shadows /courses/feed/ today, so call the view directly.
        from rest_framework.test import APIRequestFactory
        from api.courses.views import rss_feed
        rss = rss_feed(APIRequestFactory().get("/"))
        self.assertEqual(rss.status_code, 200)
        self.assertNotIn("zebra-internal", rss.content.decode())
        self.assertIn("zebra-public", rss.content.decode())
        self.assertEqual(self.client.get("/api/v1/courses/zebra-internal/json-ld/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/courses/zebra-public/json-ld/").status_code, 200)
