from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.access.models import Grant
from api.core.models import AdminAuditLog
from api.ops import services
from api.ops.models import ApprovalRequest

LIST = "/api/v1/admin/approvals/"
PW = "pw-12345-x"


class ApprovalApiTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.requester = User.objects.create_user(email="r@t.com", password=PW, is_staff=True)
        self.root = User.objects.create_user(email="root@t.com", password=PW, is_staff=True, is_superuser=True)
        Grant.objects.create(user=self.root, code="finance.refund.approve")
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.client = APIClient()

    def make(self, kind="refund"):
        return services.request(kind, {"amount": 5}, self.requester, "why")

    def decide(self, req, **body):
        return self.client.post(f"{LIST}{req.pk}/decide/", body, format="json")

    def test_non_staff_refused(self):
        self.assertIn(self.client.get(LIST).status_code, (401, 403))
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.get(LIST).status_code, 403)
        self.assertEqual(self.decide(self.make(), approve=True).status_code, 403)

    def test_list_pending_and_decided(self):
        pending = self.make()
        done = self.make()
        services.decide(done, self.root, False, "no")
        self.client.force_authenticate(self.root)
        ids = [r["id"] for r in self.client.get(LIST).json()["results"]]
        self.assertEqual(ids, [pending.pk])
        ids = [r["id"] for r in self.client.get(LIST + "?status=decided").json()["results"]]
        self.assertEqual(ids, [done.pk])
        self.assertEqual(len(self.client.get(LIST + "?status=all").json()["results"]), 2)
        self.assertEqual(self.client.get(LIST + "?status=bad").status_code, 400)

    def test_can_decide_flag_follows_service_rules(self):
        self.make()
        self.client.force_authenticate(self.requester)
        self.assertFalse(self.client.get(LIST).json()["results"][0]["can_decide"])
        self.client.force_authenticate(self.staff)
        self.assertFalse(self.client.get(LIST).json()["results"][0]["can_decide"])
        self.client.force_authenticate(self.root)
        row = self.client.get(LIST).json()["results"][0]
        self.assertTrue(row["can_decide"])
        self.assertTrue(row["superuser_only"])

    def test_superuser_approves_and_audit_row_exists(self):
        req = self.make()
        self.client.force_authenticate(self.root)
        res = self.decide(req, approve=True, note="ok")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "approved")
        self.assertTrue(AdminAuditLog.objects.filter(approval_id=str(req.pk), action="approval_approved").exists())

    def test_no_self_decide(self):
        User = get_user_model()
        root2 = User.objects.create_user(email="root2@t.com", password=PW, is_staff=True, is_superuser=True)
        Grant.objects.create(user=root2, code="finance.refund.approve")
        req = services.request("refund", {}, root2, "why")
        self.client.force_authenticate(root2)
        self.assertEqual(self.decide(req, approve=True).status_code, 403)
        req.refresh_from_db()
        self.assertEqual(req.status, "pending")

    def test_plain_staff_cannot_decide_superuser_kind(self):
        req = self.make("export")
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.decide(req, approve=True).status_code, 403)
        self.assertEqual(ApprovalRequest.objects.get(pk=req.pk).status, "pending")

    def test_second_decision_and_bad_input_are_400(self):
        req = self.make()
        self.client.force_authenticate(self.root)
        self.assertEqual(self.decide(req, approve="yes").status_code, 400)
        self.assertEqual(self.decide(req, approve=False).status_code, 200)
        self.assertEqual(self.decide(req, approve=True).status_code, 400)
        self.assertEqual(self.client.post(f"{LIST}999999/decide/", {"approve": True}, format="json").status_code, 404)
