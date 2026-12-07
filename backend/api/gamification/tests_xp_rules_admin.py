from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.gamification.models import XPRule

URL = "/api/v1/admin/xp-rules/"


class XPRuleAdminApiTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(email="s@t.com", password="pw-12345-x", is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password="pw-12345-x")
        call_command("seed_xp_rules")
        self.rule = XPRule.objects.first()
        self.client = APIClient()

    def patch(self, **body):
        return self.client.patch(f"{URL}{self.rule.pk}/", body, format="json")

    def test_non_staff_refused(self):
        self.assertIn(self.client.get(URL).status_code, (401, 403))
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.get(URL).status_code, 403)
        self.assertEqual(self.patch(xp=5, reason="x").status_code, 403)

    def test_list_returns_every_seeded_rule(self):
        self.client.force_authenticate(self.staff)
        body = self.client.get(URL).json()
        self.assertEqual(len(body["results"]), XPRule.objects.count())
        self.assertEqual((body["min"], body["max"]), (0, 1000))

    def test_edit_saves_and_writes_one_audit_row(self):
        self.client.force_authenticate(self.staff)
        res = self.patch(xp=77, active=False, reason="Owner asked")
        self.assertEqual(res.status_code, 200)
        self.rule.refresh_from_db()
        self.assertEqual((self.rule.xp, self.rule.active), (77, False))
        entry = AdminAuditLog.objects.get(model_name="XPRule")
        self.assertEqual(entry.user, self.staff)
        self.assertEqual(entry.changes["xp"]["after"], 77)
        self.assertEqual(entry.reason, "Owner asked")

    def test_out_of_range_and_bad_input_change_nothing(self):
        self.client.force_authenticate(self.staff)
        before = self.rule.xp
        for body in (
            {"xp": -1, "reason": "x"}, {"xp": 1001, "reason": "x"}, {"xp": True, "reason": "x"},
            {"xp": 1.5, "reason": "x"}, {"xp": "5", "reason": "x"}, {"active": "no", "reason": "x"},
            {"xp": 5}, {"reason": "x"}, {"verb": "other", "xp": 5, "reason": "x"},
        ):
            self.assertEqual(self.patch(**body).status_code, 400, body)
        self.rule.refresh_from_db()
        self.assertEqual(self.rule.xp, before)
        self.assertFalse(AdminAuditLog.objects.filter(model_name="XPRule").exists())

    def test_range_edges_ok_and_delete_not_allowed(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.patch(xp=0, reason="x").status_code, 200)
        self.assertEqual(self.patch(xp=1000, reason="x").status_code, 200)
        self.assertEqual(self.client.delete(f"{URL}{self.rule.pk}/").status_code, 405)

    def test_unknown_rule_is_404(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.patch(f"{URL}999999/", {"xp": 1, "reason": "x"}, format="json").status_code, 404)
