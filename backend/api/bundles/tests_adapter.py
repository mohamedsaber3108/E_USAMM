"""P07 T9: BundleAdapter is read-only and returns one shape over both systems."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from api.bundles import adapter
from api.bundles.models import Bundle
from api.courses.models import Course, CourseBundle, CourseCategory

User = get_user_model()


class BundleAdapterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.inst = User.objects.create_user(
            email="inst@test.com", password="pw12345!", first_name="In", last_name="St"
        )
        cls.cat = CourseCategory.objects.create(name="Cat", slug="cat")

    def _course(self, n, status="published"):
        return Course.objects.create(
            title=f"C{n}", slug=f"c{n}", description="d", category=self.cat,
            instructor=self.inst, status=status, duration_hours=1,
            pricing_type="one_time", price=Decimal("10.00"), currency="EGP",
        )

    def _cb(self, courses=(), **kw):
        kw.setdefault("title", "CB")
        kw.setdefault("is_official", True)
        cb = CourseBundle.objects.create(**kw)
        cb.courses.set(courses)
        return cb

    def _bundle(self, courses=(), sims=(), journeys=(), **kw):
        n = Bundle.objects.count() + 1
        kw.setdefault("name", f"B{n}")
        kw.setdefault("slug", f"b{n}")
        kw.setdefault("description", "d")
        # Bundle.save() reads its M2M, which fails before the first insert.
        b = Bundle.objects.bulk_create([Bundle(**kw)])[0]
        b.courses.set(courses)
        b.simulations.set(sims)
        b.career_journeys.set(journeys)
        return b

    # --- one shape over both systems
    def test_both_systems_list_in_one_shape(self):
        c1, c2 = self._course(1), self._course(2)
        cb = self._cb([c2, c1], title="Old", title_ar="قديم", price=Decimal("99.50"))
        b = self._bundle([c1], name="New", name_ar="جديد", price=Decimal("20.00"), currency="USD")
        views = adapter.list_bundles()
        self.assertEqual([v.source for v in views], ["course_bundle", "bundle"])
        old, new = views
        self.assertEqual((old.id, old.title, old.title_ar), (cb.pk, "Old", "قديم"))
        self.assertEqual(old.courses, (c1.pk, c2.pk))
        self.assertEqual(old.extra_items, ())
        self.assertEqual((old.price_minor, old.currency, old.is_purchasable), (9950, "EGP", True))
        self.assertEqual((new.id, new.title, new.title_ar), (b.pk, "New", "جديد"))
        self.assertEqual((new.price_minor, new.currency), (2000, "USD"))
        self.assertEqual(set(old.__dataclass_fields__), set(new.__dataclass_fields__))

    def test_filter_by_source_and_bad_source(self):
        self._cb([self._course(1)])
        self._bundle([self._course(2)])
        self.assertEqual([v.source for v in adapter.list_bundles("bundle")], ["bundle"])
        self.assertEqual([v.source for v in adapter.list_bundles("course_bundle")], ["course_bundle"])
        with self.assertRaises(ValueError):
            adapter.list_bundles("nope")
        with self.assertRaises(ValueError):
            adapter.get_bundle("nope", 1)

    def test_get_same_id_in_both_tables_and_missing(self):
        c = self._course(1)
        cb = self._cb([c])
        b = self._bundle([c])
        self.assertEqual(adapter.get_bundle("course_bundle", cb.pk).source, "course_bundle")
        self.assertEqual(adapter.get_bundle("bundle", b.pk).source, "bundle")
        self.assertIsNone(adapter.get_bundle("bundle", 999999))
        self.assertIsNone(adapter.get_bundle("course_bundle", 999999))

    def test_extra_items_for_new_bundle(self):
        from api.simulations.models import CareerJourney, SimulationTemplate
        from api.courses.models import Domain

        dom = Domain.objects.create(name="D", slug="d")
        sim = SimulationTemplate.objects.create(title="S", slug="s", description="d")
        jr = CareerJourney.objects.create(domain=dom, title="J", slug="j", description="d")
        b = self._bundle([self._course(1)], sims=[sim], journeys=[jr])
        v = adapter.get_bundle("bundle", b.pk)
        self.assertEqual(v.extra_items, (("simulation", sim.pk), ("career_journey", jr.pk)))
        # only extra items, no course: still not empty, so purchasable
        only = adapter.get_bundle("bundle", self._bundle([], sims=[sim]).pk)
        self.assertTrue(only.is_purchasable)

    def test_personal_course_bundle_is_not_listed(self):
        self._cb([self._course(1)], user=self.inst)
        self.assertEqual(adapter.list_bundles(), [])
        cb = CourseBundle.objects.get()
        self.assertIsNone(adapter.get_bundle("course_bundle", cb.pk))

    # --- price in minor units
    def test_minor_units_rounding_and_edges(self):
        cases = [
            ("0", 0), ("0.00", 0), ("0.004", 0), ("0.005", 1), ("0.006", 1),
            ("1.004", 100), ("1.005", 101), ("1.015", 102), ("99.99", 9999),
            ("100", 10000), ("12345678.90", 1234567890), ("-5", 0),
        ]
        for text, expected in cases:
            with self.subTest(price=text):
                self.assertEqual(adapter.to_minor_units(Decimal(text)), expected)
        self.assertEqual(adapter.to_minor_units(None), 0)
        self.assertEqual(adapter.to_minor_units(12.5), 1250)
        self.assertEqual(adapter.to_minor_units("7.25"), 725)

    def test_zero_price_is_kept_and_purchasable(self):
        cb = self._cb([self._course(1)], price=Decimal("0.00"))
        v = adapter.get_bundle("course_bundle", cb.pk)
        self.assertEqual(v.price_minor, 0)
        self.assertTrue(v.is_purchasable)

    def test_no_discount_applied(self):
        b = self._bundle(
            [self._course(1)], price=Decimal("80.00"), original_price=Decimal("100.00"),
            discount_percentage=50,
        )
        self.assertEqual(adapter.get_bundle("bundle", b.pk).price_minor, 8000)

    def test_currency_kept(self):
        cb = self._cb([self._course(1)], price=Decimal("5.00"), currency="USD")
        self.assertEqual(adapter.get_bundle("course_bundle", cb.pk).currency, "USD")

    # --- is_purchasable
    def test_inactive_not_purchasable(self):
        c = self._course(1)
        cb = self._cb([c], is_active=False)
        b = self._bundle([c], is_active=False)
        self.assertFalse(adapter.get_bundle("course_bundle", cb.pk).is_purchasable)
        self.assertFalse(adapter.get_bundle("bundle", b.pk).is_purchasable)

    def test_unpublished_not_purchasable(self):
        c, draft = self._course(1), self._course(2, status="draft")
        not_official = self._cb([c], is_official=False)
        with_draft = self._cb([c, draft])
        b_draft = self._bundle([c, draft])
        sub_only = self._bundle([c], pricing_type="subscription")
        self.assertFalse(adapter.get_bundle("course_bundle", not_official.pk).is_purchasable)
        self.assertFalse(adapter.get_bundle("course_bundle", with_draft.pk).is_purchasable)
        self.assertFalse(adapter.get_bundle("bundle", b_draft.pk).is_purchasable)
        self.assertFalse(adapter.get_bundle("bundle", sub_only.pk).is_purchasable)

    def test_empty_bundle(self):
        cb = self._cb([])
        b = self._bundle([])
        for v in (adapter.get_bundle("course_bundle", cb.pk), adapter.get_bundle("bundle", b.pk)):
            self.assertEqual((v.courses, v.extra_items, v.is_purchasable), ((), (), False))

    def test_arabic_title_falls_back_to_english(self):
        cb = self._cb([self._course(1)], title="Only EN", title_ar="")
        b = self._bundle([self._course(2)], name="Only EN 2", name_ar="")
        self.assertEqual(adapter.get_bundle("course_bundle", cb.pk).title_ar, "Only EN")
        self.assertEqual(adapter.get_bundle("bundle", b.pk).title_ar, "Only EN 2")

    # --- read only, bounded queries
    def test_query_count_is_bounded(self):
        courses = [self._course(i) for i in range(5)]
        for _ in range(8):
            self._cb(courses)
            self._bundle(courses)
        with self.assertNumQueries(6):  # 2 for CourseBundle, 4 for Bundle, not per row
            self.assertEqual(len(adapter.list_bundles()), 16)
        with self.assertNumQueries(2):
            adapter.list_bundles("course_bundle")

    def test_get_query_count_is_bounded(self):
        b = self._bundle([self._course(1), self._course(2)])
        with self.assertNumQueries(4):
            adapter.get_bundle("bundle", b.pk)

    def test_adapter_writes_nothing(self):
        c = self._course(1)
        cb, b = self._cb([c]), self._bundle([c])
        before = (cb.updated_at, b.updated_at)
        adapter.list_bundles()
        adapter.get_bundle("bundle", b.pk)
        cb.refresh_from_db()
        b.refresh_from_db()
        self.assertEqual((cb.updated_at, b.updated_at), before)
