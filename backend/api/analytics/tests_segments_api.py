"""WG-2: GET /analytics/admin/segments/. Counts only, small groups hidden, flag off = 404."""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.access.models import Grant
from api.analytics.models import Segment

User = get_user_model()
URL = "/api/v1/analytics/admin/segments/"
PW = "pw-not-secret-1"


def mk(n, **kw):
    return User.objects.create_user(email=f"sg{n}@example.test", password=PW, **kw)


class SegmentsApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.coded = mk(1, is_staff=True)
        Grant.objects.create(user=cls.coded, code="analytics.report.view")
        cls.plain_staff = mk(2, is_staff=True)
        cls.learner = mk(3)
        cls.seg = Segment.objects.create(name="wg2 never activated", definition={"kind": "never_activated"})
        cls.bad = Segment.objects.create(name="wg2 broken", definition={"kind": "nope"})

    def get(self, user=None):
        c = APIClient()
        if user is not None:
            c.force_authenticate(user)
        return c.get(URL)

    def test_permission_first_then_flag(self):
        self.assertIn(self.get().status_code, (401, 403))
        self.assertEqual(self.get(self.learner).status_code, 403)
        self.assertEqual(self.get(self.plain_staff).status_code, 403)
        self.assertEqual(self.get(self.coded).status_code, 404)  # flag off by default

    @override_settings(OPS_SEGMENTS_ENABLED=True)
    def test_lists_counts_without_learner_data(self):
        r = self.get(self.coded)
        self.assertEqual(r.status_code, 200)
        body = r.json()
        row = next(x for x in body["results"] if x["id"] == self.seg.pk)
        self.assertEqual((row["count"], row["suppressed"], row["invalid"]), (None, True, False))  # 1 learner < 5
        broken = next(x for x in body["results"] if x["id"] == self.bad.pk)
        self.assertTrue(broken["invalid"])
        self.assertNotIn("sg3@example.test", r.content.decode())
        self.assertTrue(any(x["kind"] == "stuck_on_lesson" for x in body["not_available"]))

    @override_settings(OPS_SEGMENTS_ENABLED=True)
    def test_count_shown_at_five_learners(self):
        for n in range(10, 15):
            mk(n)
        row = next(x for x in self.get(self.coded).json()["results"] if x["id"] == self.seg.pk)
        self.assertEqual((row["count"], row["suppressed"]), (6, False))  # sg3 + five new, never signed in
