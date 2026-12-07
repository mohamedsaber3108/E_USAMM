"""P03-S2-T07: learner insights endpoint (flag, own data, numbers)."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.analytics.models import LearningEvent
from api.knowledge.models import Concept
from api.learning.models import ConceptMastery

User = get_user_model()
URL = "/api/v1/analytics/my-insights/"


def flag(on):
    FeatureFlag.objects.update_or_create(key="learner_insights", defaults={"enabled": on})


def event(user, verb, days_ago=0, **result):
    n = LearningEvent.objects.count()
    return LearningEvent.objects.create(
        actor=user, verb=verb, object_type="card", object_id=str(n),
        result=result, timestamp=timezone.now() - timedelta(days=days_ago, minutes=1))


class InsightsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="in@t.com", password="pw-Strong-123!")
        self.other = User.objects.create_user(email="in2@t.com", password="pw-Strong-123!")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_anonymous_refused(self):
        self.assertIn(APIClient().get(URL).status_code, (401, 403))

    def test_off_by_default_and_reads_nothing(self):
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"enabled": False})

    def test_flag_row_off(self):
        flag(False)
        self.assertEqual(self.client.get(URL).json(), {"enabled": False})

    def test_on_empty_learner(self):
        flag(True)
        body = self.client.get(URL).json()
        self.assertTrue(body["enabled"])
        self.assertEqual(body["mastery"]["concepts_tracked"], 0)
        self.assertEqual(body["mastery"]["weakest"], [])
        self.assertEqual(body["time"], {"days": 30, "minutes": 0})
        self.assertEqual(body["review"], {"window_days": 14, "days_reviewed": 0})

    def test_mastery_numbers(self):
        flag(True)
        a, b, c = (Concept.objects.create(name_en=n) for n in ("A", "B", "C"))
        ConceptMastery.objects.create(user=self.user, concept=a, p_mastery=0.9)
        ConceptMastery.objects.create(user=self.user, concept=b, p_mastery=0.2, misconception_flag=True)
        ConceptMastery.objects.create(user=self.user, concept=c, p_mastery=0.5)
        ConceptMastery.objects.create(user=self.other, concept=a, p_mastery=0.1)
        m = self.client.get(URL).json()["mastery"]
        self.assertEqual(m["concepts_tracked"], 3)
        self.assertEqual(m["concepts_mastered"], 1)
        self.assertEqual(m["average_mastery"], 0.53)
        self.assertEqual(m["misconceptions"], 1)
        self.assertEqual([w["name_en"] for w in m["weakest"]], ["B", "C"])

    def test_time_counts_own_events_in_window_only(self):
        flag(True)
        event(self.user, "completed", duration_sec=600)
        event(self.user, "completed", days_ago=5, duration_sec=300)
        event(self.user, "completed", days_ago=40, duration_sec=9000)
        event(self.other, "completed", duration_sec=9000)
        event(self.user, "completed", duration_sec=True)
        self.assertEqual(self.client.get(URL).json()["time"]["minutes"], 15)

    def test_review_days_counts_distinct_days(self):
        flag(True)
        event(self.user, "reviewed", days_ago=1)
        event(self.user, "reviewed", days_ago=1)
        event(self.user, "reviewed", days_ago=3)
        event(self.user, "reviewed", days_ago=30)
        event(self.user, "answered", days_ago=2)
        event(self.other, "reviewed", days_ago=2)
        self.assertEqual(self.client.get(URL).json()["review"]["days_reviewed"], 2)
