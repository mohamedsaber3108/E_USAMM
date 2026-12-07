"""Staff scenarios API: list, permissions, superuser-only publish."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.simulations.models_experience import AdvisorProfile, ScenarioPresentation

User = get_user_model()
LIST = "/api/v1/simulations/admin/scenarios/"
PUBLISH = LIST + "publish/"


class AdminScenariosApiTests(TestCase):
    def setUp(self):
        pw = "Str0ng-Test-Pass!42"
        self.learner = User.objects.create_user(email="l@t.com", password=pw)
        self.staff = User.objects.create_user(email="s@t.com", password=pw, is_staff=True)
        self.root = User.objects.create_user(email="r@t.com", password=pw, is_staff=True, is_superuser=True)
        self.en = ScenarioPresentation.objects.create(
            scenario="marketing_budget_v2", locale="en", briefing={"title": "Budget", "role": "Lead"})
        self.ar = ScenarioPresentation.objects.create(scenario="marketing_budget_v2", locale="ar", briefing={})
        AdvisorProfile.objects.create(scenario="marketing_budget_v2", key="cfo", name_en="CFO", name_ar="المالي")

    def api(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c

    def test_denied_for_anonymous_and_learner(self):
        self.assertIn(self.api().get(LIST).status_code, (401, 403))
        self.assertEqual(self.api(self.learner).get(LIST).status_code, 403)
        self.assertEqual(self.api(self.learner).post(PUBLISH, {"ids": [self.en.pk]}, format="json").status_code, 403)

    def test_staff_lists_with_briefing_and_advisors(self):
        r = self.api(self.staff).get(LIST)
        self.assertEqual(r.status_code, 200)
        row = r.data["results"][0]
        self.assertEqual(row["scenario"], "marketing_budget_v2")
        self.assertEqual(row["status"], "draft")
        self.assertEqual(len(row["presentations"]), 2)
        en = [p for p in row["presentations"] if p["locale"] == "en"][0]
        self.assertEqual(en["title"], "Budget")
        self.assertEqual(row["advisors"][0]["key"], "cfo")

    def test_staff_cannot_publish(self):
        r = self.api(self.staff).post(PUBLISH, {"ids": [self.en.pk]}, format="json")
        self.assertEqual(r.status_code, 403)
        self.en.refresh_from_db()
        self.assertEqual(self.en.status, "draft")

    def test_superuser_publishes_and_audit(self):
        r = self.api(self.root).post(PUBLISH, {"ids": [self.en.pk, self.ar.pk]}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["published"], 2)
        self.assertEqual(ScenarioPresentation.objects.published().count(), 2)
        self.assertTrue(AdminAuditLog.objects.filter(model_name="ScenarioPresentation", action="publish").exists())
        row = self.api(self.root).get(LIST).data["results"][0]
        self.assertEqual(row["status"], "published")

    def test_bad_ids_rejected(self):
        c = self.api(self.root)
        self.assertEqual(c.post(PUBLISH, {"ids": []}, format="json").status_code, 400)
        self.assertEqual(c.post(PUBLISH, {"ids": ["x"]}, format="json").status_code, 400)
        self.assertEqual(c.post(PUBLISH, {"ids": [999999]}, format="json").status_code, 404)
