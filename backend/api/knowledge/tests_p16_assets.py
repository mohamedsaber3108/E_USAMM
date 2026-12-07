"""P16 slice 2 T1: KnowledgeAsset model and staff endpoints (KB_ASSETS_ENABLED)."""

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.knowledge.models import Concept, KnowledgeAsset

BASE = "/api/v1/knowledge/kb-manager/assets/"


class AssetBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.learner = User.objects.create_user(email="a_learner@example.com", password="x-Pass-12345")
        cls.staff = User.objects.create_user(email="a_staff@example.com", password="x-Pass-12345", is_staff=True)
        cls.concept = Concept.objects.create(name_en="Supply", name_ar="العرض")

    def asset(self, **kw):
        kw.setdefault("kind", "misconception")
        kw.setdefault("text", "People think price never moves.")
        return KnowledgeAsset.objects.create(concept=self.concept, **kw)

    def client_for(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c


class ModelTests(AssetBase):
    def test_new_asset_is_draft_and_cannot_start_approved(self):
        self.assertEqual(self.asset().status, "draft")
        with self.assertRaises(ValidationError):
            self.asset(status="approved")

    def test_staff_approves_and_is_recorded(self):
        a = self.asset()
        a.set_status("approved", self.staff)
        a.refresh_from_db()
        self.assertEqual((a.status, a.reviewed_by_id), ("approved", self.staff.pk))
        self.assertIsNotNone(a.reviewed_at)

    def test_non_staff_cannot_approve(self):
        a = self.asset()
        with self.assertRaises(ValidationError):
            a.set_status("approved", self.learner)
        with self.assertRaises(ValidationError):
            a.set_status("approved", None)
        a.refresh_from_db()
        self.assertEqual(a.status, "draft")

    def test_empty_text_cannot_be_approved(self):
        a = self.asset(text="", text_ar="  ")
        with self.assertRaises(ValidationError):
            a.set_status("approved", self.staff)

    def test_retired_is_final_and_no_backwards_move(self):
        a = self.asset()
        a.set_status("approved", self.staff)
        with self.assertRaises(ValidationError):
            a.set_status("draft", self.staff)
        a.set_status("retired", self.staff)
        with self.assertRaises(ValidationError):
            a.set_status("approved", self.staff)


@override_settings(KB_ASSETS_ENABLED=True)
class EndpointOnTests(AssetBase):
    def test_anonymous_and_learner_refused(self):
        a = self.asset()
        for who in (None, self.learner):
            c = self.client_for(who)
            self.assertIn(c.get(BASE).status_code, (401, 403))
            self.assertIn(c.post(f"{BASE}{a.pk}/status/", {"status": "approved"}).status_code, (401, 403))

    def test_staff_lists_and_filters(self):
        self.asset()
        self.asset(kind="analogy")
        r = self.client_for(self.staff).get(BASE + "?kind=analogy")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["enabled"])
        self.assertEqual([x["kind"] for x in r.data["results"]], ["analogy"])
        self.assertEqual(r.data["results"][0]["concept_name_ar"], "العرض")

    def test_staff_approves_with_audit_row(self):
        a = self.asset()
        r = self.client_for(self.staff).post(f"{BASE}{a.pk}/status/", {"status": "approved"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["status"], "approved")
        self.assertTrue(AdminAuditLog.objects.filter(model_name="KnowledgeAsset", object_id=str(a.pk)).exists())

    def test_quota_block_only_when_quota_flag_on(self):
        c = self.client_for(self.staff)
        self.assertNotIn("quota", c.get(BASE).data)
        with override_settings(KB_ASSET_QUOTA_ENABLED=True):
            q = c.get(BASE).data["quota"]
        self.assertEqual(q["need"], 2)
        self.assertEqual(q["shortfalls"][0]["concept"], self.concept.pk)

    def test_bad_status_and_bad_move_are_400(self):
        a = self.asset()
        c = self.client_for(self.staff)
        self.assertEqual(c.post(f"{BASE}{a.pk}/status/", {"status": "nope"}, format="json").status_code, 400)
        self.assertEqual(c.post(f"{BASE}{a.pk}/status/", {"status": "draft"}, format="json").status_code, 400)
        self.assertEqual(c.post(f"{BASE}99999/status/", {"status": "approved"}, format="json").status_code, 404)


@override_settings(KB_ASSETS_ENABLED=False)
class EndpointOffTests(AssetBase):
    def test_list_says_off_and_returns_nothing(self):
        self.asset()
        r = self.client_for(self.staff).get(BASE)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.data["enabled"])
        self.assertEqual(r.data["results"], [])

    def test_status_change_is_refused_and_asset_stays_draft(self):
        a = self.asset()
        r = self.client_for(self.staff).post(f"{BASE}{a.pk}/status/", {"status": "approved"}, format="json")
        self.assertEqual(r.status_code, 404)
        a.refresh_from_db()
        self.assertEqual(a.status, "draft")
