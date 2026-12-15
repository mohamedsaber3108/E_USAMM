"""WT-01: /sitemap.xml is real XML from Django and lists only public pages."""
from pathlib import Path
from urllib.parse import urlparse
from unittest import expectedFailure
from xml.etree import ElementTree

from django.test import TestCase

from api.courses.models import Course, CourseCategory, Domain
from api.users.models import User

NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
NGINX = Path(__file__).resolve().parents[3] / "deploy" / "nginx-eusam.conf"


class SitemapXmlTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password="Str0ng-Test-Pass!42")

        def make(slug, **extra):
            fields = dict(
                title=slug, slug=slug, description="d", category=cat, difficulty="beginner",
                duration_hours=1, instructor=teacher, status="published", is_internal=False,
            )
            fields.update(extra)
            return Course.objects.create(**fields)

        for i in range(36):
            make(f"pub-{i}")
        make("a-draft", status="draft")
        make("an-internal", is_internal=True)

    def _locs(self):
        r = self.client.get("/sitemap.xml")
        self.assertEqual(r.status_code, 200)
        self.assertIn("xml", r["Content-Type"])
        root = ElementTree.fromstring(r.content)
        return [e.text for e in root.findall("s:url/s:loc", NS)]

    def test_xml_lists_35_plus_courses(self):
        locs = self._locs()
        courses = [u for u in locs if "/courses/pub-" in u]
        self.assertGreaterEqual(len(courses), 35)

    def test_hides_draft_and_internal_courses(self):
        text = " ".join(self._locs())
        self.assertNotIn("a-draft", text)
        self.assertNotIn("an-internal", text)

    def test_lists_no_private_or_noindex_pages(self):
        for loc in self._locs():
            for bad in ("/admin", "/django-admin", "/api/", "/login", "/register", "/dashboard",
                        "/profile", "/learn/", "/ai-coach", "/my-"):
                self.assertNotIn(bad, loc)

    def test_static_pages_are_real_routes(self):
        paths = {urlparse(u).path for u in self._locs()}
        for path in ("/", "/courses", "/categories", "/careers"):
            self.assertIn(path, paths)

    # Finding: SECURE_PROXY_SSL_HEADER is set only in config/settings/production.py, so under
    # the default test settings the proxy header is ignored and <loc> is http://. Remove the
    # decorator once a settings fix or a Sitemap protocol="https" lands.
    @expectedFailure
    def test_locs_use_https_behind_proxy_header(self):
        r = self.client.get("/sitemap.xml", HTTP_X_FORWARDED_PROTO="https")
        root = ElementTree.fromstring(r.content)
        locs = [e.text for e in root.findall("s:url/s:loc", NS)]
        self.assertTrue(locs)
        for loc in locs:
            self.assertTrue(loc.startswith("https://"), loc)

    def test_nginx_proxies_sitemap_to_django(self):
        conf = NGINX.read_text()
        block = conf.split("location = /sitemap.xml", 1)[1].split("}", 1)[0]
        self.assertIn("proxy_pass http://127.0.0.1:8002", block)
