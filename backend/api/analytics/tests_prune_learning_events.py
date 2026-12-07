from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from api.analytics.models import LearningEvent

User = get_user_model()


class PruneLearningEventsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="prune@t.com", password="pw-Strong-123!")
        self.now = timezone.now()

    def _make(self, age_days, n=1):
        for i in range(n):
            LearningEvent.objects.create(
                actor=self.user, verb="answered", object_type="card",
                object_id=str(i), timestamp=self.now - timedelta(days=age_days),
            )

    def _run(self, *args):
        out = StringIO()
        call_command("prune_learning_events", *args, stdout=out)
        return out.getvalue()

    def test_dry_run_deletes_nothing(self):
        self._make(500, 3)
        out = self._run("--dry-run")
        self.assertIn("3 learning events", out)
        self.assertEqual(LearningEvent.objects.count(), 3)

    def test_cutoff_boundary(self):
        self._make(401)  # older than 400 days: deleted
        self._make(399)  # newer: kept
        self._run()
        self.assertEqual(LearningEvent.objects.count(), 1)
        self.assertEqual(LearningEvent.objects.get().timestamp, self.now - timedelta(days=399))

    def test_days_option(self):
        self._make(40)
        self._make(10)
        self._run("--days", "30")
        self.assertEqual(LearningEvent.objects.count(), 1)

    def test_batches(self):
        self._make(500, 7)
        self._make(1, 2)
        out = self._run("--batch-size", "3")
        self.assertIn("deleted 7 ", out)
        self.assertEqual(LearningEvent.objects.count(), 2)
