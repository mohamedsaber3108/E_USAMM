"""P24-A2 T4: filters on the staff users list (flag USERS_BULK_ENABLED)."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.users.models import UserProfile

URL = "/api/v1/admin/users/"
User = get_user_model()


@override_settings(USERS_BULK_ENABLED=True)
class ListFilterTests(TestCase):
    def setUp(self):
        now = timezone.now()
        self.staff = User.objects.create_user(email="s@t.com", password="pw-12345-x", is_staff=True, last_login=now)
        self.invited = User.objects.create_user(email="inv@t.com", password=None)
        self.recent = User.objects.create_user(email="rec@t.com", password="pw-12345-x",
                                               last_login=now - timedelta(days=2))
        UserProfile.objects.update_or_create(user=self.recent, defaults={"language": "ar"})
        self.old = User.objects.create_user(email="old@t.com", password="pw-12345-x",
                                            last_login=now - timedelta(days=100))
        self.off = User.objects.create_user(email="off@t.com", password="pw-12345-x", is_active=False)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def ids(self, query):
        r = self.client.get(URL + "?" + query)
        self.assertEqual(r.status_code, 200, r.content)
        return {row["id"] for row in r.json()["results"]}

    def test_status(self):
        self.assertEqual(self.ids("status=invited"), {self.invited.pk})
        self.assertEqual(self.ids("status=inactive"), {self.off.pk})
        self.assertEqual(self.ids("status=active"), {self.staff.pk, self.recent.pk, self.old.pk})

    def test_language_and_last_seen(self):
        self.assertEqual(self.ids("language=ar"), {self.recent.pk})
        self.assertEqual(self.ids("seen_within_days=7"), {self.staff.pk, self.recent.pk})
        self.assertEqual(self.ids("not_seen_for_days=30"), {self.invited.pk, self.old.pk, self.off.pk})

    def test_course(self):
        cat = CourseCategory.objects.create(name="C", slug="c")
        course = Course.objects.create(
            title="T", slug="t", description="d", category=cat, instructor=self.staff, status="published",
            duration_hours=1, pricing_type="free", price=0, currency="EGP")
        CourseEnrollment.objects.create(user=self.old, course=course)
        self.assertEqual(self.ids(f"course={course.pk}"), {self.old.pk})

    def test_bad_values_are_400(self):
        for q in ("status=x", "language=zz", "seen_within_days=0", "not_seen_for_days=abc", "course=x"):
            self.assertEqual(self.client.get(URL + "?" + q).status_code, 400, q)

    def test_unicode_digits_and_huge_ids_are_400(self):
        bad = ("seen_within_days=%C2%B2", "not_seen_for_days=%D9%A3%D9%A0", "course=%C2%B2",
               "course=99999999999999999999", "course=2147483648", "tag=%D9%A1", "tag=99999999999999999999",
               "tag=-1", "seen_within_days=99999999999999999999")
        for q in bad:
            r = self.client.get(URL + "?" + q)
            self.assertEqual(r.status_code, 400, q)
            self.assertTrue(r.json().get("error"), q)

    def test_bad_page_values_use_defaults(self):
        for q in ("page=%C2%B2", "page=abc", "page=-3", "page=0", "page=99999999999999999999",
                  "page_size=%D9%A3", "page_size=0", "page_size=-1", "page_size=xyz"):
            r = self.client.get(URL + "?" + q)
            self.assertEqual(r.status_code, 200, q)
        r = self.client.get(URL + "?page_size=5000")
        self.assertEqual(r.json()["page_size"], 100)
        self.assertEqual(self.client.get(URL + "?page=abc").json()["page"], 1)

    def test_filters_ignored_while_flag_off(self):
        with override_settings(USERS_BULK_ENABLED=False):
            self.assertEqual(len(self.ids("status=invited")), 5)
