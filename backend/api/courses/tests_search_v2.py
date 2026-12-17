"""WT-27a: Arabic-tolerant course search behind WT_SEARCH_V2_ENABLED."""
from io import StringIO

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.search_normalize import MAX_QUERY_CHARS, normalize_ar
from api.courses.models import Course
from api.courses.tests_journey_models import JourneyModelsBase

# (stored title, query spelled differently)
PAIRS = [
    ("أمان", "امان"),
    ("إدارة", "اداره"),
    ("آلة", "اله"),
    ("مدرسة", "مدرسه"),
    ("مستشفى", "مستشفي"),
    ("الكِتَابُ", "الكتاب"),
    ("المــدرسة", "المدرسه"),
    ("دورة ١٢٣", "دورة 123"),
    ("برمجة", "برمجه"),
    ("إنترنت", "انترنت"),
    ("ٱلسحابة", "السحابه"),
    ("قاعدة بيانات", "قاعده بيانات"),
]


def ids(resp):
    data = resp.json()
    rows = data["results"] if isinstance(data, dict) and "results" in data else data
    return [r["slug"] for r in rows]


class SearchV2Base(JourneyModelsBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.client = APIClient()

    def make(self, title, slug):
        return Course.objects.create(
            title=title, slug=slug, description="d", category=self.course.category,
            difficulty="beginner", duration_hours=1, instructor=self.teacher, status="published",
        )

    def search(self, q):
        cache.clear()
        return ids(self.client.get("/api/v1/courses/", {"search": q}))


class NormalizerTests(TestCase):
    def test_folds(self):
        self.assertEqual(normalize_ar("الـــسحابةُ ١٢٣"), "السحابه 123")
        self.assertEqual(normalize_ar("  A   b "), "a b")
        self.assertEqual(normalize_ar(None), "")


class SearchV2Tests(SearchV2Base):
    @override_settings(WT_SEARCH_V2_ENABLED=True)
    def test_twelve_spelling_pairs_find_the_course(self):
        for i, (stored, query) in enumerate(PAIRS):
            self.make(stored, f"c{i}")
        for i, (stored, query) in enumerate(PAIRS):
            with self.subTest(stored=stored, query=query):
                self.assertIn(f"c{i}", self.search(query))

    @override_settings(WT_SEARCH_V2_ENABLED=False)
    def test_flag_off_keeps_old_behaviour(self):
        self.make("أمان", "c0")
        self.assertEqual(self.search("امان"), [])
        self.assertEqual(self.search("أمان"), ["c0"])

    @override_settings(WT_SEARCH_V2_ENABLED="true")
    def test_flag_must_be_exactly_true(self):
        self.make("أمان", "c0")
        self.assertEqual(self.search("امان"), [])

    @override_settings(WT_SEARCH_V2_ENABLED=True)
    def test_empty_column_falls_back_to_old_match(self):
        c = self.make("أمان", "c0")
        Course.objects.filter(pk=c.pk).update(search_normalized=None)
        self.assertEqual(self.search("أمان"), ["c0"])
        self.assertEqual(self.search("امان"), [])

    @override_settings(WT_SEARCH_V2_ENABLED=True)
    def test_description_still_searchable(self):
        c = self.make("x", "c0")
        Course.objects.filter(pk=c.pk).update(description="hello world")
        self.assertEqual(self.search("hello"), ["c0"])

    @override_settings(WT_SEARCH_V2_ENABLED=True)
    def test_query_is_capped(self):
        self.make("a" * 100, "c0")
        self.assertEqual(MAX_QUERY_CHARS, 100)
        # the tail "zzz" is cut off, so the first 100 chars match
        self.assertEqual(self.search("a" * 100 + "zzz"), ["c0"])

    @override_settings(WT_SEARCH_V2_ENABLED=True)
    def test_hostile_query_is_plain_text(self):
        self.make("x", "c0")
        self.assertEqual(self.search("'; select 1 --"), [])

    def test_save_fills_column_and_update_fields_leaves_it(self):
        c = self.make("أمان", "c0")
        self.assertEqual(c.search_normalized, "امان")
        c.title = "Other"
        c.save(update_fields=["title"])
        c.refresh_from_db()
        self.assertEqual(c.search_normalized, "امان")


class BackfillTests(SearchV2Base):
    def run_cmd(self, *args):
        out = StringIO()
        call_command("backfill_search_normalized", *args, stdout=out)
        return out.getvalue()

    def test_fills_and_is_idempotent(self):
        for i in range(5):
            c = self.make(f"مدرسة {i}", f"c{i}")
        Course.objects.update(search_normalized=None)
        self.assertIn("6 updated", self.run_cmd("--batch-size", "2"))  # 5 + the base course
        self.assertEqual(Course.objects.filter(search_normalized__isnull=True).count(), 0)
        self.assertEqual(Course.objects.get(slug="c0").search_normalized, "مدرسه 0")
        self.assertIn("0 updated", self.run_cmd())
