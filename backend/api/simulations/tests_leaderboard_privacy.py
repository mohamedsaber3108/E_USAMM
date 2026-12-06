"""Release 1.1 privacy hotfix: the simulation leaderboard."""

import json

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase

from api.courses.models import Domain
from api.simulations.models import SimulationResult, SimulationSession, SimulationTemplate

User = get_user_model()


class SimulationLeaderboardPrivacyTests(APITestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Mkt", slug="mkt-lb", icon="x")
        self.tpl = SimulationTemplate.objects.create(
            title="T", slug="t-lb", description="d", domain=domain
        )
        self.alice = self._result("alice.secret@example.test", "Alice", 90)
        self.mail = self._result("mailname@example.test", "bob@example.test", 80)
        self.phone = self._result("phone.user@example.test", "Call 01234567890", 70)
        self.hidden = self._result("hidden.user@example.test", "Hana", 60, opt_out=True)
        self.viewer = User.objects.create_user(email="viewer.lb@example.test", password="pw-not-secret-1")
        self.staff = User.objects.create_user(
            email="staff.lb@example.test", password="pw-not-secret-1", is_staff=True
        )

    def _result(self, email, first_name, score, opt_out=False):
        user = User.objects.create_user(email=email, password="pw-not-secret-1", first_name=first_name)
        if opt_out:
            user.profile.leaderboard_opt_out = True
            user.profile.save()
        session = SimulationSession.objects.create(user=user, template=self.tpl)
        SimulationResult.objects.create(
            session=session, user=user, template=self.tpl, final_score=score,
            final_grade="A", time_spent_seconds=10, phases_completed=1,
            hints_used=0, optimal_decisions=1, total_decisions=1,
        )
        return user

    def get(self, user=None):
        client = APIClient()
        if user:
            client.force_authenticate(user)
        return client.get("/api/v1/simulations/templates/t-lb/leaderboard/")

    def test_anonymous_sees_names_only(self):
        resp = self.get()
        self.assertEqual(resp.status_code, 200)
        text = json.dumps(resp.json())
        for u in (self.alice, self.mail, self.phone, self.hidden):
            self.assertNotIn(u.email.split("@")[0], text)
        self.assertNotIn("bob@example.test", text)
        self.assertNotIn("01234567890", text)
        self.assertNotIn("Hana", text)
        for row in resp.json():
            self.assertIsNone(row["user_id"])
            self.assertIsNone(row["avatar"])
            self.assertFalse(row["is_self"])
        self.assertEqual([r["username"] for r in resp.json()], ["Alice", "Learner #2", "Learner #3"])

    def test_learner_gets_no_ids_or_avatar_and_own_flag(self):
        resp = self.get(self.viewer)
        for row in resp.json():
            self.assertIsNone(row["user_id"])
            self.assertIsNone(row["avatar"])
        resp = self.get(self.alice)
        self.assertEqual([r["is_self"] for r in resp.json()], [True, False, False])

    def test_staff_keeps_ids_but_never_emails_or_hidden_users(self):
        resp = self.get(self.staff)
        rows = resp.json()
        self.assertEqual(rows[0]["user_id"], self.alice.id)
        text = json.dumps(rows)
        self.assertNotIn("alice.secret", text)
        self.assertNotIn("Hana", text)
