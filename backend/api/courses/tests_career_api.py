"""T-15: Career course API (service key, read-only, rate limited)."""
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from .models import Course, CourseCategory, CourseEnrollment, Domain

User = get_user_model()
KEY = "test-key-not-a-secret-0123456789abcdef"
PASSWORD = "Str0ng-Test-Pass!42"
COURSES = "/api/v1/career-api/courses/"
ENROLS = "/api/v1/career-api/enrollments/"


LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "career-api-tests"}}


@override_settings(CAREER_API_KEY=KEY, CAREER_API_RATE="100/min", CACHES=LOCMEM)
class CareerApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.learner = User.objects.create_user(email="l@example.com", password=PASSWORD)
        self.other = User.objects.create_user(email="o@example.com", password=PASSWORD)
        domain = Domain.objects.create(name="Technology", slug="technology", icon="x")
        cat = CourseCategory.objects.create(name="Programming", slug="programming", domain=domain)
        self.pub = Course.objects.create(
            title="Python Basics", slug="py", description="d", category=cat,
            difficulty="beginner", duration_hours=1, instructor=self.learner, status="published")
        self.draft = Course.objects.create(
            title="Secret Draft", slug="dr", description="d", category=cat,
            difficulty="beginner", duration_hours=1, instructor=self.learner, status="draft")
        CourseEnrollment.objects.create(user=self.learner, course=self.pub)
        CourseEnrollment.objects.create(user=self.learner, course=self.draft)
        EmailAddress.objects.create(user=self.learner, email="l@example.com", verified=True, primary=True)
        EmailAddress.objects.create(user=self.other, email="o@example.com", verified=False, primary=True)

    def get(self, path="", key=KEY):
        h = {"HTTP_X_CAREER_KEY": key} if key is not None else {}
        return self.client.get(COURSES + path, **h)

    def lookup(self, email, key=KEY):
        return self.client.post(ENROLS, {"email": email}, format="json", HTTP_X_CAREER_KEY=key)

    def test_missing_or_wrong_key_is_403(self):
        self.assertEqual(self.get(key=None).status_code, 403)
        self.assertEqual(self.get(key="wrong").status_code, 403)
        self.assertEqual(self.lookup("l@example.com", key="wrong").status_code, 403)

    @override_settings(CAREER_API_KEY="")
    def test_api_off_answers_503_even_with_a_key(self):
        self.assertEqual(self.get(key="anything").status_code, 503)
        self.assertEqual(self.lookup("l@example.com", key="anything").status_code, 503)

    def test_lists_only_published_courses(self):
        data = self.get().json()
        self.assertEqual([c["slug"] for c in data["results"]], ["py"])
        self.assertEqual(data["count"], 1)

    def test_search_and_limit_cap(self):
        self.assertEqual(self.get("?q=zzz").json()["count"], 0)
        self.assertEqual(self.get("?q=python").json()["count"], 1)
        self.assertEqual(self.get("?limit=abc").status_code, 200)
        self.assertEqual(self.get("?limit=9999").status_code, 200)

    def test_post_is_refused_on_courses_and_get_on_enrollments(self):
        self.assertEqual(self.client.post(COURSES, {}, HTTP_X_CAREER_KEY=KEY).status_code, 405)
        self.assertEqual(self.client.get(ENROLS, HTTP_X_CAREER_KEY=KEY).status_code, 405)

    def test_verified_email_gets_published_enrolments_only(self):
        rows = self.lookup("L@Example.com").json()["results"]
        self.assertEqual([r["course_slug"] for r in rows], ["py"])
        self.assertNotIn("email", rows[0])

    def test_unverified_and_unknown_email_get_the_same_empty_answer(self):
        self.assertEqual(self.lookup("o@example.com").json(), {"results": []})
        self.assertEqual(self.lookup("nobody@example.com").json(), {"results": []})

    def test_bad_email_is_400(self):
        self.assertEqual(self.lookup("not-an-email").status_code, 400)

    def test_nothing_is_written(self):
        before = CourseEnrollment.objects.count()
        self.lookup("l@example.com")
        self.get()
        self.assertEqual(CourseEnrollment.objects.count(), before)

    @override_settings(CAREER_API_RATE="2/min")
    def test_valid_calls_are_rate_limited(self):
        cache.clear()
        self.assertEqual(self.get().status_code, 200)
        self.assertEqual(self.get().status_code, 200)
        self.assertEqual(self.get().status_code, 429)

    @override_settings(CAREER_API_BAD_KEY_RATE="2/min")
    def test_wrong_keys_cannot_lock_out_the_real_key(self):
        cache.clear()
        self.assertEqual(self.get(key="wrong").status_code, 403)
        self.assertEqual(self.get(key="wrong").status_code, 403)
        self.assertEqual(self.get(key="wrong").status_code, 429)
        self.assertEqual(self.get().status_code, 200)

    @override_settings(CAREER_API_KEY="short-key")
    def test_short_key_means_off(self):
        self.assertEqual(self.get(key="short-key").status_code, 503)

    def test_limit_is_capped_at_50(self):
        cat = self.pub.category
        for i in range(55):
            Course.objects.create(
                title="C%02d" % i, slug="c%02d" % i, description="d", category=cat,
                difficulty="beginner", duration_hours=1, instructor=self.learner, status="published")
        data = self.get("?limit=9999").json()
        self.assertEqual(len(data["results"]), 50)
        self.assertEqual(data["count"], 56)
