from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.gamification.models import Challenge, UserChallenge, XPTransaction


class ChallengeProgressServerDrivenTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            email="l@example.com", password="x-Strong-pass-1"
        )
        now = timezone.now()
        self.challenge = Challenge.objects.create(
            title="Three cards", description="d", challenge_type="daily",
            target_count=3, action_type="complete_cards", xp_reward=50,
            starts_at=now - timedelta(hours=1), ends_at=now + timedelta(days=1),
        )
        self.uc = UserChallenge.objects.create(user=self.user, challenge=self.challenge)
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.url = f"/api/v1/gamification/my-challenges/{self.uc.id}/progress/"

    def _challenge_xp(self):
        return XPTransaction.objects.filter(user=self.user, source="challenge_complete").count()

    def test_client_increment_is_ignored(self):
        r = self.client.post(self.url, {"increment": 1000}, format="json")
        self.assertEqual(r.status_code, 200)
        self.uc.refresh_from_db()
        self.assertEqual(self.uc.progress, 0)
        self.assertEqual(self.uc.status, "active")
        self.assertEqual(self._challenge_xp(), 0)

    def test_patch_cannot_set_progress(self):
        r = self.client.patch(
            f"/api/v1/gamification/my-challenges/{self.uc.id}/",
            {"progress": 3, "status": "completed"}, format="json",
        )
        self.assertEqual(r.status_code, 405)
        self.uc.refresh_from_db()
        self.assertEqual(self.uc.progress, 0)

    def test_matching_xp_advances_and_completes_once(self):
        for i in range(4):
            XPTransaction.objects.create(
                user=self.user, amount=5, source="card_complete",
                source_type="card", source_id=i + 1,
            )
        self.uc.refresh_from_db()
        self.assertEqual(self.uc.status, "completed")
        self.assertEqual(self.uc.progress, 3)
        self.assertEqual(self._challenge_xp(), 1)

    def test_unrelated_xp_does_not_advance(self):
        XPTransaction.objects.create(user=self.user, amount=5, source="login")
        self.uc.refresh_from_db()
        self.assertEqual(self.uc.progress, 0)
