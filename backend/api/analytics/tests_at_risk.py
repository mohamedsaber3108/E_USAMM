"""P20-A1 T10: explainable at-risk score, editable settings, staff-only routes, flag off."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.analytics.models import AtRiskSettings
from api.core.models import AdminAuditLog
from api.programs.models import LearnerCohortState
from api.programs.tests_learner_state import ON as PROGRAMS_ON, StateBase
from services import at_risk

User = get_user_model()
PW = "Str0ng-Test-Pass!42"
RISK_ON = dict(OPS_AT_RISK_ENABLED=True)


class ScoreTests(TestCase):
    def mk(self, email, joined_days=30, login_days=None):
        user = User.objects.create_user(email=email, password=PW)
        User.objects.filter(pk=user.pk).update(
            date_joined=timezone.now() - timedelta(days=joined_days),
            last_login=timezone.now() - timedelta(days=login_days) if login_days is not None else None,
        )
        user.refresh_from_db()
        return user

    def fired(self, result):
        return {f["key"] for f in result["factors"] if f["fired"]}

    def test_never_activated_old_account_scores_its_weight_and_explains_it(self):
        res = at_risk.score(self.mk("a@t.local", joined_days=10))
        self.assertEqual(self.fired(res), {"never_activated"})
        self.assertEqual((res["score"], res["band"]), (30, "medium"))
        row = next(f for f in res["factors"] if f["key"] == "never_activated")
        self.assertEqual((row["weight"], row["points"]), (30, 30))
        self.assertTrue(row["label_en"] and row["label_ar"])

    def test_new_account_is_not_flagged(self):
        res = at_risk.score(self.mk("b@t.local", joined_days=1))
        self.assertEqual((res["score"], res["band"]), (0, "low"))

    def test_inactive_user_fires_inactive_only(self):
        res = at_risk.score(self.mk("c@t.local", login_days=20))
        self.assertEqual(self.fired(res), {"inactive"})
        self.assertEqual(res["score"], 35)

    def test_recent_login_is_low(self):
        self.assertEqual(at_risk.score(self.mk("d@t.local", login_days=2))["score"], 0)

    def test_changed_settings_change_the_result_with_no_code_change(self):
        user = self.mk("e@t.local", login_days=20)
        cfg = at_risk.validate_config({"factors": {"inactive": {"days": 30, "weight": 80}}, "bands": {"high": 70}})
        res = at_risk.score(user, config=cfg)
        self.assertEqual(res["score"], 0)  # 20 days is under the new 30-day rule
        cfg = at_risk.validate_config({"factors": {"inactive": {"days": 7, "weight": 80}}, "bands": {"high": 70}})
        res = at_risk.score(user, config=cfg)
        self.assertEqual((res["score"], res["band"]), (80, "high"))

    def test_disabled_factor_scores_nothing(self):
        user = self.mk("f@t.local", login_days=20)
        cfg = at_risk.validate_config({"factors": {"inactive": {"enabled": False}}})
        self.assertEqual(at_risk.score(user, config=cfg)["score"], 0)

    def test_invalid_config_is_refused(self):
        for bad in (
            {"factors": {"nope": {}}},
            {"factors": {"inactive": {"weight": 101}}},
            {"factors": {"inactive": {"weight": True}}},
            {"factors": {"inactive": {"days": 0}}},
            {"factors": {"inactive": {"colour": 1}}},
            {"bands": {"medium": 70, "high": 60}},
            {"extra": 1},
            "text",
        ):
            with self.assertRaises(ValidationError, msg=str(bad)):
                at_risk.validate_config(bad)

    def test_bad_stored_config_falls_back_to_defaults(self):
        AtRiskSettings.objects.create(config={"factors": {"inactive": {"weight": 9999}}})
        self.assertEqual(at_risk.load_config(), at_risk.DEFAULTS)

    def test_score_is_capped_at_100(self):
        user = self.mk("g@t.local", login_days=20)
        cfg = at_risk.validate_config({"factors": {"inactive": {"weight": 100}, "open_staff_tasks": {"weight": 100}}})
        self.assertLessEqual(at_risk.score(user, config=cfg)["score"], 100)


@override_settings(**PROGRAMS_ON)
class CohortSignalTests(StateBase):
    def test_cohort_signals_from_learner_state_are_reused(self):
        self.age()
        self.sync()  # RQ-058 rules: inactive in a running cohort gives an at-risk state and an open task
        res = at_risk.score(self.learner)
        self.assertIn("open_staff_tasks", {f["key"] for f in res["factors"] if f["fired"]})
        self.assertNotIn("missed_sessions", {f["key"] for f in res["factors"] if f["fired"]})
        LearnerCohortState.objects.filter(user=self.learner, cohort=self.ca).update(
            reasons=["inactive", "missed_sessions"]
        )
        res = at_risk.score(self.learner)
        self.assertIn("missed_sessions", {f["key"] for f in res["factors"] if f["fired"]})
        self.assertGreaterEqual(res["score"], 35)


class RouteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user(email="l@t.local", password=PW)
        cls.staff = User.objects.create_user(email="s@t.local", password=PW, is_staff=True)
        cls.root = User.objects.create_superuser(email="r@t.local", password=PW)

    def call(self, user, method, path, body=None):
        client = APIClient()
        if user:
            client.force_authenticate(user)
        return getattr(client, method)(path, body or {}, format="json")

    def learner_url(self):
        return f"/api/v1/admin/learner-risk/{self.learner.pk}/"

    SETTINGS = "/api/v1/admin/learner-risk/settings/"

    def test_flag_off_is_404_for_staff_and_permission_comes_first(self):
        self.assertEqual(self.call(self.staff, "get", self.learner_url()).status_code, 404)
        self.assertEqual(self.call(self.staff, "get", self.SETTINGS).status_code, 404)
        self.assertIn(self.call(None, "get", self.learner_url()).status_code, (401, 403))
        self.assertEqual(self.call(self.learner, "get", self.learner_url()).status_code, 403)

    @override_settings(**RISK_ON)
    def test_staff_reads_learner_score_and_learner_cannot(self):
        res = self.call(self.staff, "get", self.learner_url())
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["user_id"], self.learner.pk)
        self.assertIn("factors", res.data)
        self.assertEqual(self.call(self.learner, "get", self.learner_url()).status_code, 403)
        self.assertEqual(self.call(self.learner, "get", self.SETTINGS).status_code, 403)
        self.assertEqual(self.call(self.staff, "get", "/api/v1/admin/learner-risk/999999/").status_code, 404)

    @override_settings(**RISK_ON)
    def test_only_super_admin_changes_settings_with_a_reason_and_it_is_audited(self):
        body = {"config": {"factors": {"inactive": {"days": 21}}}, "reason": "tune"}
        self.assertEqual(self.call(self.staff, "put", self.SETTINGS, body).status_code, 403)
        self.assertEqual(self.call(self.root, "put", self.SETTINGS, {"config": body["config"]}).status_code, 400)
        res = self.call(self.root, "put", self.SETTINGS, body)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(at_risk.load_config()["factors"]["inactive"]["days"], 21)
        self.assertTrue(AdminAuditLog.objects.filter(action="at_risk_settings_changed").exists())
        bad = self.call(self.root, "put", self.SETTINGS, {"config": {"factors": {"inactive": {"days": 0}}}, "reason": "x"})
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(at_risk.load_config()["factors"]["inactive"]["days"], 21)
