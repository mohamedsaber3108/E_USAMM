"""T-21a: crawler HTML for a course page."""
from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Course, CourseCategory, Domain

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"


class CourseSeoPageTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(email="t@example.com", password=PASSWORD)
        domain = Domain.objects.create(name="Technology", slug="technology", icon="x")
        cat = CourseCategory.objects.create(name="Programming", slug="programming", domain=domain)
        base = dict(category=cat, difficulty="beginner", duration_hours=1, instructor=user)
        self.pub = Course.objects.create(
            title="Python Basics", slug="py", description="Learn Python.", status="published", **base)
        self.draft = Course.objects.create(
            title="Secret Draft", slug="dr", description="d", status="draft", **base)
        self.evil = Course.objects.create(
            title='A "quoted" <b>title</b>', slug="evil",
            description="x</script><script>alert(1)</script>", status="published", **base)
        self.ar = Course.objects.create(
            title="Arabic", title_ar="بايثون", description="d", description_ar="تعلم بايثون",
            language="ar", slug="ar", status="published", **base)

    def test_published_course_has_title_description_canonical_jsonld(self):
        r = self.client.get("/seo/courses/py/")
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn("<title>Python Basics | E-USAM</title>", html)
        self.assertIn('<meta name="description" content="Learn Python.">', html)
        self.assertIn('<link rel="canonical" href="https://edu.usamif.com/courses/py">', html)
        self.assertIn('"@type": "Course"', html)
        self.assertIn('lang="en" dir="ltr"', html)

    def test_draft_and_missing_courses_are_404(self):
        self.assertEqual(self.client.get("/seo/courses/dr/").status_code, 404)
        self.assertEqual(self.client.get("/seo/courses/nope/").status_code, 404)

    def test_course_text_is_escaped(self):
        html = self.client.get("/seo/courses/evil/").content.decode()
        self.assertNotIn("<b>title</b>", html)
        self.assertNotIn("</script><script>", html)
        self.assertEqual(html.count("<script"), 1)

    def test_arabic_course_is_rtl_with_arabic_text(self):
        html = self.client.get("/seo/courses/ar/").content.decode()
        self.assertIn('lang="ar" dir="rtl"', html)
        self.assertIn("<h1>بايثون</h1>", html)

    def test_post_is_refused(self):
        self.assertEqual(self.client.post("/seo/courses/py/").status_code, 405)

    def test_arabic_course_without_arabic_title_is_ltr(self):
        self.ar.title_ar = ""
        self.ar.save()
        html = self.client.get("/seo/courses/ar/").content.decode()
        self.assertIn('lang="en" dir="ltr"', html)
        self.assertIn("<h1>Arabic</h1>", html)

    def test_cache_headers_vary_by_user_agent(self):
        r = self.client.get("/seo/courses/py/")
        self.assertEqual(r["Cache-Control"], "public, max-age=3600")
        self.assertIn("User-Agent", r["Vary"])
