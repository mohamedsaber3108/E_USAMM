"""P13B-S2-T03: a new simulation run (legacy, dynamic, v2) asks the entitlement seam.
Flag off changes nothing; flag on gives 402 when not granted, or counts one run."""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.billing.models import EntitlementOverride, FeatureDefinition, UsageCounter, UsageEvent
from api.simulations.models import SimulationSession, SimulationTemplate

User = get_user_model()
KEY = "sim.runs_per_day"
V2 = "/api/v1/simulations/sim/v2/sessions/"
LEGACY = "/api/v1/simulations/sessions/start/"
DYNAMIC = "/api/v1/simulations/dynamic/start/"


@override_settings(SIM_ENGINE_V2_ENABLED=True)
class SimStartEntitlementTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(email="s@t.com", password="Str0ng-Test-Pass!42")
        self.feature = FeatureDefinition.objects.create(
            key=KEY, name="Runs", value_type="int", period="day", default_value=0
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _flag_on(self):
        FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": True})

    def _v2(self):
        return self.client.post(V2, {"scenario": "marketing_budget_v2", "seed": 1}, format="json")

    def test_flag_off_no_grant_still_201_and_nothing_counted(self):
        self.assertEqual(self._v2().status_code, 201)
        self.assertEqual(UsageCounter.objects.count(), 0)
        self.assertEqual(UsageEvent.objects.count(), 0)

    def test_flag_on_no_grant_gives_402_with_contract_shape(self):
        self._flag_on()
        response = self._v2()
        self.assertEqual(response.status_code, 402)
        body = response.json()
        self.assertEqual(set(body), {"code", "feature", "limit", "used", "resets_at", "upsell"})
        self.assertEqual((body["code"], body["feature"]), ("feature_locked", KEY))
        self.assertEqual(SimulationSession.objects.count(), 0)

    def test_flag_on_grant_counts_each_start_and_stops_at_limit(self):
        EntitlementOverride.objects.create(user=self.user, feature=self.feature, value=2)
        self._flag_on()
        self.assertEqual(self._v2().status_code, 201)
        self.assertEqual(self._v2().status_code, 201)
        self.assertEqual(UsageCounter.objects.get().used, 2)
        response = self._v2()
        self.assertEqual(response.status_code, 402)
        self.assertEqual(response.json()["code"], "entitlement_exceeded")
        self.assertEqual(response.json()["limit"], 2)
        self.assertEqual(UsageCounter.objects.get().used, 2)  # the refused call counted nothing
        self.assertEqual(SimulationSession.objects.count(), 2)

    def test_counter_is_one_atomic_update_per_start(self):
        EntitlementOverride.objects.create(user=self.user, feature=self.feature, value=5)
        self._flag_on()
        self._v2()
        event = UsageEvent.objects.get()
        self.assertEqual((event.units, event.used_after), (1, 1))
        self.assertTrue(event.idempotency_key.startswith("sim-start:"))

    def test_legacy_and_dynamic_start_give_402_when_flag_on_and_no_grant(self):
        self._flag_on()
        legacy = SimulationTemplate.objects.create(slug="lg", title="L", description="d", is_active=True)
        from api.courses.models import Domain
        from api.simulations.models import ProfessionProfile, SimulationPhase

        profile = ProfessionProfile.objects.create(domain=Domain.objects.create(name="T", slug="t", icon="x"))
        dyn = SimulationTemplate.objects.create(
            slug="dy", title="D", description="d", is_active=True,
            simulation_mode="dynamic", profession_profile=profile,
        )
        SimulationPhase.objects.create(template=legacy, phase_id="p1", title="p")
        r1 = self.client.post(LEGACY, {"template_slug": legacy.slug}, format="json")
        r2 = self.client.post(DYNAMIC, {"template_slug": dyn.slug}, format="json")
        self.assertEqual((r1.status_code, r2.status_code), (402, 402))
        self.assertEqual(r2.json()["feature"], KEY)
        self.assertEqual(SimulationSession.objects.count(), 0)
