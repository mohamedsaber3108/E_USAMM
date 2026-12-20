"""WT-02a: SEO shell routes (per-route head tags, escaping, drafts, flag, same text as SEO.tsx)."""
import json
import re
import tempfile
import unittest
from html import unescape
from pathlib import Path

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import resolve

from api.core import seo_shell
from api.courses.models import Certificate, Course, CourseCategory, Domain
from api.programs.models import Program

User = get_user_model()
REPO = Path(__file__).resolve().parents[3]
SEO_TSX = REPO / "frontend" / "src" / "components" / "SEO.tsx"
EN_JSON = REPO / "frontend" / "src" / "i18n" / "en.json"
HOSTILE = '"><script>alert(1)</script> & \'x\' <img src=x onerror=alert(2)>'


def tags(html):
    """title, description, canonical, og, twitter values as the browser would read them."""
    out = {"title": unescape(re.search(r"<title>(.*?)</title>", html, re.S).group(1))}
    for m in re.finditer(r'<meta (name|property)="([^"]+)" content="([^"]*)">', html):
        out[m.group(2)] = unescape(m.group(3))
    m = re.search(r'<link rel="canonical" href="([^"]*)">', html)
    if m:
        out["canonical"] = unescape(m.group(1))
    return out


@override_settings(WT_SEO_SHELL_ENABLED=True, SEO_SHELL_INDEX_HTML="/nonexistent/index.html")
class SeoShellTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(email="t@example.com", password="Str0ng-Test-Pass!42",
                                        first_name="Secret", last_name="Person")
        domain = Domain.objects.create(name="Technology", slug="technology", icon="x")
        cat = CourseCategory.objects.create(name="Programming", slug="programming", domain=domain)
        base = dict(category=cat, difficulty="beginner", duration_hours=1, instructor=user)
        self.pub = Course.objects.create(title="Python Basics", slug="py", description="Learn Python.", status="published", **base)
        self.nodesc = Course.objects.create(title="No Desc", slug="nd", description="", status="published", **base)
        self.draft = Course.objects.create(title="Secret Draft Title", slug="dr", description="Secret draft text", status="draft", **base)
        self.internal = Course.objects.create(title="Internal Only", slug="in", description="d", status="published", is_internal=True, **base)
        self.evil = Course.objects.create(title=HOSTILE, slug="evil", description=HOSTILE, status="published", **base)
        self.prog = Program.objects.create(slug="dip", title_en="Data Diploma", description_en="A diploma.", status="published")
        self.prog_draft = Program.objects.create(slug="pd", title_en="Secret Program", description_en="Secret program text", status="draft")
        self.cert = Certificate.objects.create(
            user=user, course=self.pub, certificate_id="CERT-1", completion_date="2026-01-01T00:00:00Z",
            verification_code="a" * 64)

    def get(self, path):
        return self.client.get(path)

    def test_home_tags(self):
        r = self.get("/seo/shell/")
        self.assertEqual(r.status_code, 200)
        t = tags(r.content.decode())
        self.assertEqual(t["title"], "AI-Powered Learning Platform | E-USAM")
        self.assertEqual(t["canonical"], "https://edu.usamif.com/")
        self.assertEqual(t["og:url"], "https://edu.usamif.com/")
        self.assertEqual(t["og:title"], t["title"])
        self.assertEqual(t["twitter:title"], t["title"])
        self.assertEqual(t["twitter:description"], t["description"])
        self.assertEqual(t["twitter:card"], "summary_large_image")
        self.assertEqual(t["og:image"], "https://edu.usamif.com/og-image.jpg")

    def test_course_tags(self):
        t = tags(self.get("/seo/shell/courses/py/").content.decode())
        self.assertEqual(t["title"], "Python Basics | E-USAM")
        self.assertEqual(t["description"], "Learn Python.")
        self.assertEqual(t["canonical"], "https://edu.usamif.com/courses/py")
        self.assertEqual(t["og:description"], "Learn Python.")
        self.assertEqual(t["robots"], "index, follow")

    def test_course_without_description_uses_the_spa_fallback(self):
        t = tags(self.get("/seo/shell/courses/nd/").content.decode())
        self.assertEqual(t["description"], "Learn No Desc on E-USAM. Interactive card-based learning with gamification.")

    def test_course_description_is_cut_at_160(self):
        Course.objects.filter(pk=self.pub.pk).update(description="x" * 400)
        t = tags(self.get("/seo/shell/courses/py/").content.decode())
        self.assertEqual(t["description"], "x" * 160)

    def test_program_tags(self):
        t = tags(self.get("/seo/shell/programs/dip/").content.decode())
        self.assertEqual(t["title"], "Data Diploma | E-USAM")
        self.assertEqual(t["description"], "A diploma.")
        self.assertEqual(t["canonical"], "https://edu.usamif.com/programs/dip")

    def test_certificate_tags_never_show_a_name(self):
        for code in ("a" * 64, "CERT-1", "SIM-ABCDEF0123456789", "unknown-code"):
            body = self.get(f"/seo/shell/certificates/verify/{code}/").content.decode()
            t = tags(body)
            self.assertEqual(t["title"], "A certificate | E-USAM")
            self.assertEqual(t["canonical"], f"https://edu.usamif.com/certificates/verify/{code}")
            for word in ("Secret", "Person", "Python"):
                self.assertNotIn(word, body)

    def test_certificate_code_with_odd_characters_is_404(self):
        self.assertEqual(self.get("/seo/shell/certificates/verify/a%20b/").status_code, 404)
        self.assertEqual(self.get("/seo/shell/certificates/verify/" + "a" * 101 + "/").status_code, 404)

    def test_draft_internal_and_unknown_items_get_generic_meta(self):
        for path in ("/seo/shell/courses/dr/", "/seo/shell/courses/in/", "/seo/shell/courses/nope/",
                     "/seo/shell/programs/pd/", "/seo/shell/programs/nope/"):
            r = self.get(path)
            body = r.content.decode()
            self.assertEqual(r.status_code, 200, path)
            for leak in ("Secret", "Internal Only", "draft text"):
                self.assertNotIn(leak, body, path)
            t = tags(body)
            self.assertEqual(t["title"], seo_shell.DEFAULT_TITLE)
            self.assertEqual(t["description"], seo_shell.DEFAULT_DESCRIPTION)
            self.assertEqual(t["canonical"], "https://edu.usamif.com/")
            self.assertEqual(t["robots"], "noindex, nofollow")

    def test_hostile_text_is_escaped(self):
        body = self.get("/seo/shell/courses/evil/").content.decode()
        self.assertNotIn("<script>", body)
        self.assertNotIn("<img", body)
        self.assertNotIn("onerror=alert(2)>", body)
        self.assertIn("&lt;script&gt;", body)
        self.assertIn("&quot;", body)
        t = tags(body)  # decodes back to the same text a user would see
        self.assertEqual(t["title"], f"{HOSTILE} | E-USAM")
        self.assertEqual(t["description"], HOSTILE[:160])

    def test_html_response_headers_and_head(self):
        r = self.client.head("/seo/shell/courses/py/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.post("/seo/shell/").status_code, 405)

    def test_browser_user_agent_gets_the_same_tags(self):
        a = self.client.get("/seo/shell/courses/py/", HTTP_USER_AGENT="Twitterbot/1.0").content
        b = self.client.get("/seo/shell/courses/py/", HTTP_USER_AGENT="Mozilla/5.0 Firefox").content
        self.assertEqual(a, b)

    def test_body_is_the_same_index_html(self):
        with tempfile.TemporaryDirectory() as d:
            index = Path(d) / "index.html"
            index.write_text(
                '<!doctype html><html lang="en"><head><meta charset="UTF-8">'
                "<title>Old</title>"
                '<meta name="description" content="old">'
                '<meta property="og:title" content="old">'
                '<meta name="twitter:title" content="old">'
                '<link rel="canonical" href="https://old.example/">'
                '<script type="module" src="/assets/app.js"></script></head>'
                '<body><div id="root"></div></body></html>', encoding="utf-8")
            with override_settings(SEO_SHELL_INDEX_HTML=str(index)):
                body = self.get("/seo/shell/courses/py/").content.decode()
        self.assertIn('<script type="module" src="/assets/app.js"></script>', body)
        self.assertIn('<body><div id="root"></div></body>', body)
        self.assertNotIn("old", body.replace("Python Basics", ""))
        self.assertEqual(body.count("<title>"), 1)
        self.assertEqual(body.count('rel="canonical"'), 1)
        self.assertEqual(tags(body)["title"], "Python Basics | E-USAM")


class SeoShellFlagTests(TestCase):
    PATHS = ("/seo/shell/", "/seo/shell/courses/py/", "/seo/shell/programs/dip/", "/seo/shell/certificates/verify/abc/")

    @override_settings(WT_SEO_SHELL_ENABLED=False)
    def test_flag_off_is_404_on_every_route(self):
        for p in self.PATHS:
            self.assertEqual(self.client.get(p).status_code, 404, p)

    def test_flag_is_off_by_default(self):
        from django.conf import settings
        self.assertFalse(settings.WT_SEO_SHELL_ENABLED)

    def test_routes_are_mounted_without_auth(self):
        for p in self.PATHS:
            self.assertEqual(resolve(p).func.__module__, "api.core.seo_shell")


@unittest.skipUnless(SEO_TSX.exists() and EN_JSON.exists(), "frontend files not in this checkout")
class SameTextAsSeoTsxTests(unittest.TestCase):
    """The shell text must be the text SEO.tsx sets (no cloaking). Read from the real files."""

    @classmethod
    def setUpClass(cls):
        cls.src = SEO_TSX.read_text(encoding="utf-8")
        cls.en = json.loads(EN_JSON.read_text(encoding="utf-8"))

    def const(self, name):
        m = re.search(rf"const {name} = '((?:[^'\\]|\\.)*)'", self.src)
        self.assertIsNotNone(m, name)
        return m.group(1).replace("\\'", "'")

    def test_default_title_description_image_and_base(self):
        self.assertEqual(seo_shell.DEFAULT_TITLE, self.const("defaultTitle"))
        self.assertEqual(seo_shell.DEFAULT_DESCRIPTION, self.const("defaultDescription"))
        self.assertEqual(seo_shell.DEFAULT_IMAGE, self.const("baseUrl") + self.const("defaultImage"))

    def test_title_rule(self):
        self.assertIn("`${title} | E-USAM`", self.src)
        self.assertEqual(seo_shell.spa_title("X"), "X | E-USAM")
        self.assertEqual(seo_shell.spa_title(""), self.const("defaultTitle"))

    def test_page_text_comes_from_the_english_locale(self):
        self.assertEqual(seo_shell.LANDING_TITLE, self.en["landing"]["seoTitle"])
        self.assertEqual(seo_shell.LANDING_DESCRIPTION, self.en["landing"]["seoDescription"])
        self.assertEqual(
            seo_shell.COURSE_FALLBACK_DESCRIPTION,
            self.en["courseDetail"]["seoDesc"].replace("{{title}}", "{title}"))

    def test_page_files_still_use_the_same_inputs(self):
        pages = REPO / "frontend" / "src" / "pages"
        course = (pages / "CourseDetail.tsx").read_text(encoding="utf-8")
        self.assertIn("course.description?.slice(0, 160)", course)
        self.assertIn("url={`/courses/${course.slug}`}", course)
        program = (pages / "ProgramDetail.tsx").read_text(encoding="utf-8")
        self.assertIn("description={program.description}", program)
        self.assertIn("url={`/programs/${slug}`}", program)
        self.assertIn('url="/"', (pages / "Landing.tsx").read_text(encoding="utf-8"))
        self.assertNotIn("<SEO", (pages / "CertificateVerify.tsx").read_text(encoding="utf-8"))
