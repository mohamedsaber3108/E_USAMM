"""F-03b: real-DB test. Dynamic submit_task with the AI cap at 0 does not 500.

Real objects and the real SimulationAIService. Only the cap env value is set. At cap 0
no model call is made, so the service falls back to its static result.
"""

import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.courses.models import Domain
from api.simulations.models import (
    ProfessionProfile,
    SimulationSession,
    SimulationTask,
    SimulationTemplate,
    SimulationWorld,
)
from api.simulations.views_dynamic import DynamicSimulationViewSet

User = get_user_model()


class DynamicSubmitTaskCapZeroTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="cap0@t.com", password="Str0ng-Test-Pass!42")
        domain = Domain.objects.create(name="Marketing", slug="marketing", icon="x")
        profile = ProfessionProfile.objects.create(domain=domain)
        template = SimulationTemplate.objects.create(
            title="T", slug="t-cap0", description="d", domain=domain,
            simulation_mode="dynamic", profession_profile=profile,
        )
        self.session = SimulationSession.objects.create(user=self.user, template=template, mode="dynamic")
        SimulationWorld.objects.create(
            session=self.session, company_context={"name": "Acme"}, kpi_values={"roas": 2.0}
        )
        self.task = SimulationTask.objects.create(
            session=self.session, responsibility_area="strategy", title="Pick", description="d",
            input_type="decision", status="active", max_score=20,
        )

    def test_cap_zero_submit_task_returns_fallback_and_consistent_state(self):
        request = APIRequestFactory().post(
            "/x/", {"task_id": self.task.id, "response": {"choice": "a"}}, format="json"
        )
        force_authenticate(request, user=self.user)
        with mock.patch.dict(os.environ, {"AI_USER_DAILY_CALL_MAX": "0"}):
            response = DynamicSimulationViewSet.as_view({"post": "submit_task"})(request, pk=self.session.id)
        response.render()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["score"], 10)  # static fallback: max_score // 2
        self.assertEqual(response.data["remaining_tasks"], 0)
        self.task.refresh_from_db()
        self.session.refresh_from_db()
        self.assertEqual(self.task.status, "completed")
        self.assertEqual(self.task.score, 10)
        self.assertEqual(self.session.current_score, 10)
        self.assertEqual(self.session.decisions_made, 1)
        self.assertEqual(self.session.status, "in_progress")
