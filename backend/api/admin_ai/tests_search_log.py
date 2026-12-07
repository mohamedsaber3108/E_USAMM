"""P08-S2-T11: search-query log. Switch ON and OFF, no user identity, privacy filter, admin read."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai import search_log
from api.admin_ai.models import SearchQueryDay

User = get_user_model()
URL = "/api/v1/admin/ai-control/search-queries/"


class CleanTests(SimpleTestCase):
    def test_cleans_case_and_spaces(self):
        self.assertEqual(search_log.clean("  Python   Basics "), "python basics")

    def test_arabic_text_is_kept(self):
        self.assertEqual(search_log.clean("إدارة المشاريع"), "إدارة المشاريع")

    def test_personal_looking_text_is_dropped(self):
        for text in ("me@example.com", "https://x.test/a", "www.x.test", "call 0123456789", "a", "", None, 5, "x" * 81):
            with self.subTest(text=text):
                self.assertIsNone(search_log.clean(text))

    def test_secret_shaped_text_is_dropped(self):
        self.assertIsNone(search_log.clean("password=hunter2hunter2"))


class RecordTests(TestCase):
    @override_settings(SEARCH_QUERY_LOG=False)
    def test_off_stores_nothing(self):
        self.assertFalse(search_log.record("python"))
        self.assertEqual(SearchQueryDay.objects.count(), 0)

    @override_settings(SEARCH_QUERY_LOG=True)
    def test_on_counts_per_day(self):
        search_log.record("Python")
        search_log.record("python ")
        search_log.record("sql")
        self.assertEqual(SearchQueryDay.objects.get(query="python").count, 2)
        self.assertEqual(SearchQueryDay.objects.count(), 2)

    @override_settings(SEARCH_QUERY_LOG=True)
    def test_on_drops_personal_text(self):
        self.assertFalse(search_log.record("me@example.com"))
        self.assertEqual(SearchQueryDay.objects.count(), 0)

    def test_row_has_no_user_field(self):
        names = {f.name for f in SearchQueryDay._meta.get_fields()}
        self.assertEqual(names, {"id", "day", "query", "count"})

    @override_settings(SEARCH_QUERY_LOG=True)
    def test_top_orders_by_total_and_respects_days(self):
        today = timezone.now().date()
        SearchQueryDay.objects.create(day=today, query="a1", count=2)
        SearchQueryDay.objects.create(day=today - timedelta(days=1), query="a1", count=3)
        SearchQueryDay.objects.create(day=today, query="b1", count=4)
        SearchQueryDay.objects.create(day=today - timedelta(days=40), query="old", count=99)
        self.assertEqual(search_log.top(30, 10), [{"query": "a1", "count": 5}, {"query": "b1", "count": 4}])
        self.assertEqual(search_log.top(1, 10), [{"query": "b1", "count": 4}, {"query": "a1", "count": 2}])

    def test_prune_removes_old_rows_only(self):
        today = timezone.now().date()
        SearchQueryDay.objects.create(day=today, query="new", count=1)
        SearchQueryDay.objects.create(day=today - timedelta(days=120), query="old", count=1)
        call_command("prune_search_queries", stdout=open("/dev/null", "w"))
        self.assertEqual(list(SearchQueryDay.objects.values_list("query", flat=True)), ["new"])


class CourseListHookTests(TestCase):
    @override_settings(SEARCH_QUERY_LOG=True)
    def test_catalog_search_is_counted_and_page_still_works(self):
        res = APIClient().get("/api/v1/courses/", {"search": "python"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(SearchQueryDay.objects.get(query="python").count, 1)

    @override_settings(SEARCH_QUERY_LOG=False)
    def test_catalog_search_off_stores_nothing(self):
        res = APIClient().get("/api/v1/courses/", {"search": "python"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(SearchQueryDay.objects.count(), 0)


class ViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.learner = User.objects.create_user(email="l@t.local", password="pw12345!")

    def test_anonymous_and_learner_are_refused(self):
        self.assertIn(APIClient().get(URL).status_code, (401, 403))
        c = APIClient()
        c.force_authenticate(self.learner)
        self.assertEqual(c.get(URL).status_code, 403)

    @override_settings(SEARCH_QUERY_LOG=True)
    def test_admin_reads_counts_and_flag_state(self):
        SearchQueryDay.objects.create(day=timezone.now().date(), query="python", count=3)
        c = APIClient()
        c.force_authenticate(self.root)
        body = c.get(URL, {"days": "x", "limit": "1"}).json()
        self.assertTrue(body["enabled"])
        self.assertEqual(body["days"], 30)
        self.assertEqual(body["results"], [{"query": "python", "count": 3}])

    @override_settings(SEARCH_QUERY_LOG=False)
    def test_flag_off_is_reported(self):
        c = APIClient()
        c.force_authenticate(self.root)
        self.assertFalse(c.get(URL).json()["enabled"])
