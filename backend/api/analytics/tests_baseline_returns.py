"""E0-8: funnel also reports how many learners came back 7 and 30 days after joining."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from api.analytics.models import LearningEvent
from api.analytics.views_insights import MIN_GROUP, _returned_after

User = get_user_model()


class ReturnedAfterTests(TestCase):
    def _cohort(self, n, joined_days_ago, back_after_days=None, tag="a"):
        joined = timezone.now() - timedelta(days=joined_days_ago)
        for i in range(n):
            u = User.objects.create_user(email=f"r{tag}{i}@example.test", password="pw-not-secret-1")
            User.objects.filter(pk=u.pk).update(date_joined=joined)
            if back_after_days is not None:
                LearningEvent.objects.create(
                    actor=u, verb="reviewed", object_type="card", object_id=str(i),
                    timestamp=joined + timedelta(days=back_after_days),
                )

    def test_counts_learners_back_after_7_and_30_days(self):
        self._cohort(MIN_GROUP, 40, back_after_days=31, tag="b")
        self._cohort(MIN_GROUP, 40, back_after_days=1, tag="c")
        out = _returned_after(User.objects.filter(is_staff=False))
        self.assertEqual(out["d7"]["eligible"], 2 * MIN_GROUP)
        self.assertEqual(out["d7"]["count"], MIN_GROUP)
        self.assertEqual(out["d30"]["count"], MIN_GROUP)
        self.assertEqual(out["d30"]["rate"], 0.5)

    def test_too_recent_learners_are_not_eligible(self):
        self._cohort(MIN_GROUP, 3, back_after_days=None, tag="d")
        out = _returned_after(User.objects.filter(is_staff=False))
        self.assertTrue(out["d7"]["suppressed"])
        self.assertIsNone(out["d7"]["eligible"])

    def test_small_groups_are_hidden(self):
        self._cohort(MIN_GROUP, 40, back_after_days=10, tag="e")
        self._cohort(1, 40, back_after_days=31, tag="f")
        out = _returned_after(User.objects.filter(is_staff=False))
        self.assertIsNone(out["d30"]["count"])
        self.assertTrue(out["d30"]["suppressed"])
