"""P07-S2-T07 and T10: landing section registry, public read, link governance."""

from datetime import timedelta

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .link_governance import validate_public_link
from .models import LandingSection

URL = "/api/v1/ops/landing-sections/"


class LinkGovernanceTests(SimpleTestCase):
    def test_allowed(self):
        for ok in ["", "/courses", "/courses?cat=ai", "/a/b#top"]:
            validate_public_link(ok)

    @override_settings(LINK_ALLOWED_HOSTS=["usam.example"])
    def test_allowed_host(self):
        validate_public_link("https://usam.example/x")

    def test_blocked(self):
        for bad in [
            "javascript:alert(1)", " javascript:alert(1)", "JaVaScRiPt:alert(1)", "data:text/html,x",
            "vbscript:x", "//evil.example", "/\\evil.example", "http://usam.example/x",
            "https://evil.example/x", "courses", "/x\n/y", "/go?next=https://evil.example",
            "/go?url=//evil.example", "https://u:p@usam.example/x", "/" + "a" * 600,
        ]:
            with self.assertRaises(ValidationError, msg=bad):
                validate_public_link(bad)

    @override_settings(LINK_ALLOWED_HOSTS=["usam.example"])
    def test_userinfo_trick_blocked(self):
        with self.assertRaises(ValidationError):
            validate_public_link("https://usam.example@evil.example/x")


class LandingSectionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.now = timezone.now()

    def test_save_refuses_bad_link_and_writes_history(self):
        with self.assertRaises(ValidationError):
            LandingSection.objects.create(
                key="stats",
                cta_url="javascript:alert(1)",
            )
        s = LandingSection.objects.create(
            key="stats",
            position=20,
            cta_url="/courses",
        )
        s.position = 5
        s.save()
        self.assertEqual([r.data["position"] for r in s.revisions.all()], [5, 20])

    def test_schedule_window(self):
        s = LandingSection(key="stats", publish_at=self.now + timedelta(hours=1))
        self.assertFalse(s.is_visible(self.now))
        s = LandingSection(key="stats", publish_at=self.now - timedelta(hours=1), unpublish_at=self.now - timedelta(minutes=1))
        self.assertFalse(s.is_visible(self.now))
        s = LandingSection(key="stats", publish_at=self.now - timedelta(hours=1), unpublish_at=self.now + timedelta(hours=1))
        self.assertTrue(s.is_visible(self.now))
        self.assertFalse(LandingSection(key="stats", enabled=False).is_visible(self.now))

    def test_bad_window_refused(self):
        with self.assertRaises(ValidationError):
            LandingSection.objects.create(key="stats", publish_at=self.now, unpublish_at=self.now - timedelta(hours=1))

    def test_unknown_key_refused(self):
        with self.assertRaises(ValidationError):
            LandingSection.objects.create(key="nope")

    def test_public_read_orders_and_hides(self):
        LandingSection.objects.create(key="stats", position=30)
        LandingSection.objects.create(
            key="features",
            position=10,
            title_en="F",
            title_ar="ف",
        )
        LandingSection.objects.create(key="bundles", position=20, enabled=False)
        res = APIClient().get(URL)
        self.assertEqual(res.status_code, 200)
        rows = res.json()["sections"]
        self.assertEqual([r["key"] for r in rows], ["features", "bundles", "stats"])
        self.assertEqual([r["visible"] for r in rows], [True, False, True])
        self.assertEqual(set(rows[0]), {"key", "position", "visible", "title_en", "title_ar", "cta_url"})
        self.assertEqual(rows[1], {"key": "bundles", "visible": False})

    def test_public_read_hides_copy_of_disabled_and_unscheduled(self):
        LandingSection.objects.create(
            key="bundles",
            enabled=False,
            title_en="HIDDEN-COPY-A",
            cta_url="/secret-a",
        )
        LandingSection.objects.create(
            key="stats",
            title_en="HIDDEN-COPY-B",
            cta_url="/secret-b",
            publish_at=self.now + timedelta(days=1),
        )
        LandingSection.objects.create(
            key="features",
            title_en="HIDDEN-COPY-C",
            unpublish_at=self.now - timedelta(days=1),
            publish_at=self.now - timedelta(days=2),
        )
        res = APIClient().get(URL)
        body = res.content.decode()
        for word in ("HIDDEN-COPY-A", "HIDDEN-COPY-B", "HIDDEN-COPY-C", "secret-a", "secret-b"):
            self.assertNotIn(word, body)
        self.assertEqual({r["key"]: r["visible"] for r in res.json()["sections"]},
                         {"bundles": False, "stats": False, "features": False})

    def test_history_records_acting_user(self):
        from django.contrib.auth import get_user_model

        user = get_user_model().objects.create_user(email="staff-lp@example.com", password="x")
        s = LandingSection(key="stats", position=1)
        s._actor = user
        s.save()
        s.position = 2
        s.save()  # no actor on the second write
        self.assertEqual([r.changed_by_id for r in s.revisions.all()], [None, user.pk])

    def test_public_read_empty(self):
        res = APIClient().get(URL)
        self.assertEqual((res.status_code, res.json()), (200, {"sections": []}))

    def test_write_methods_refused(self):
        self.assertEqual(APIClient().post(URL, {}, format="json").status_code, 405)

    def test_rate_limit(self):
        from rest_framework.throttling import SimpleRateThrottle

        with override_settings():
            old = dict(SimpleRateThrottle.THROTTLE_RATES)
            SimpleRateThrottle.THROTTLE_RATES["landing_sections"] = "2/min"
            try:
                codes = [APIClient().get(URL).status_code for _ in range(3)]
            finally:
                SimpleRateThrottle.THROTTLE_RATES.clear()
                SimpleRateThrottle.THROTTLE_RATES.update(old)
        self.assertEqual(codes, [200, 200, 429])
