"""F-03: dynamic simulation views run their AI calls inside the per-user budget block.

The hint action answers the typed 503 when the cap is hit. The other actions keep their
built-in static fallback (no 503), so a learner mid-simulation is not stranded.
"""

import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.simulations.views_dynamic import DynamicSimulationViewSet
from services import ai_budget

User = get_user_model()


class DynamicHintCapTests(TestCase):
    def setUp(self):
        self.learner = User.objects.create_user(email="l@t.com", password="Str0ng-Test-Pass!42")

    def _hint(self):
        seen = []

        def fake_hint(**kw):
            seen.append(ai_budget._user_id.get())
            return "a real hint" if ai_budget.reserve_call() is True else ""

        ai = mock.Mock()
        ai.generate_task_hint.side_effect = fake_hint
        session = mock.Mock(hints_used=0)
        request = APIRequestFactory().post("/x/", {"task_id": 1}, format="json")
        force_authenticate(request, user=self.learner)
        with mock.patch("api.simulations.views_dynamic.get_object_or_404", return_value=session), mock.patch(
            "api.simulations.views_dynamic.get_simulation_ai_service", return_value=ai
        ):
            response = DynamicSimulationViewSet.as_view({"post": "hint"})(request, pk=1)
        response.render()
        return response, seen, session

    def test_cap_hit_gives_typed_503_and_counts_no_hint(self):
        with mock.patch.dict(os.environ, {"AI_USER_DAILY_CALL_MAX": "0"}):
            response, seen, session = self._hint()
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data["code"], "ai_unavailable")
        self.assertEqual(seen, [self.learner.id])
        self.assertEqual(session.hints_used, 0)

    def test_under_cap_works(self):
        response, seen, _ = self._hint()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["hint"], "a real hint")
        self.assertEqual(seen, [self.learner.id])
        self.assertIsNone(ai_budget._user_id.get())
