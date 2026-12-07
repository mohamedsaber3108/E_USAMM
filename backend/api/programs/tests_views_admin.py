"""Programs staff API: permissions, create, edit, publish gate, audit."""
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.programs.models import Program, ProgramEnrollment
from api.programs.tests import Base

User = get_user_model()
LIST = "/api/v1/programs/admin/programs/"


class AdminProgramApiTests(Base):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(email="s@t.com", password="Str0ng-Test-Pass!42", is_staff=True)
        self.root = User.objects.create_user(
            email="r@t.com", password="Str0ng-Test-Pass!42", is_staff=True, is_superuser=True)

    def as_user(self, user=None):
        c = APIClient()
        if user:
            c.force_authenticate(user)
        return c

    def body(self, **kw):
        d = {
            "slug": "new-prog", "title_en": "New", "title_ar": "جديد",
            "items": [
                {"item_type": "course", "course_id": self.courses[0].pk},
                {"item_type": "simulation", "simulation_template_id": self.sim.pk},
            ],
        }
        d.update(kw)
        return d

    def test_anonymous_and_learner_denied(self):
        self.assertIn(self.as_user().get(LIST).status_code, (401, 403))
        self.assertEqual(self.as_user(self.user).get(LIST).status_code, 403)
        self.assertEqual(self.as_user(self.user).post(LIST, self.body(), format="json").status_code, 403)
        detail = f"{LIST}{self.program.pk}/"
        self.assertEqual(self.as_user(self.user).patch(detail, {"title_en": "x"}, format="json").status_code, 403)

    def test_staff_lists(self):
        r = self.as_user(self.staff).get(LIST)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["results"][0]["slug"], "p1")

    def test_staff_creates_draft_with_items_and_audit(self):
        r = self.as_user(self.staff).post(LIST, self.body(), format="json")
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["status"], "draft")
        self.assertEqual([i["item_type"] for i in r.data["items"]], ["course", "simulation"])
        self.assertTrue(AdminAuditLog.objects.filter(model_name="Program", action="create").exists())

    def test_staff_cannot_publish_superuser_can(self):
        r = self.as_user(self.staff).post(LIST, self.body(status="published"), format="json")
        self.assertEqual(r.status_code, 403)
        self.assertFalse(Program.objects.filter(slug="new-prog").exists())
        detail = f"{LIST}{self.program.pk}/"
        self.assertEqual(self.as_user(self.staff).patch(detail, {"status": "published"}, format="json").status_code, 403)
        self.program.refresh_from_db()
        self.assertEqual(self.program.status, "draft")
        r = self.as_user(self.root).patch(detail, {"status": "published"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.program.refresh_from_db()
        self.assertEqual(self.program.status, "published")

    def test_staff_edit_titles_and_items(self):
        detail = f"{LIST}{self.program.pk}/"
        r = self.as_user(self.staff).patch(
            detail, {"title_ar": "جديد", "items": [{"item_type": "course", "course_id": self.courses[1].pk}]},
            format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data["title_ar"], "جديد")
        self.assertEqual(len(r.data["items"]), 1)

    def test_bad_input_rejected(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.post(LIST, self.body(slug="Bad Slug"), format="json").status_code, 400)
        self.assertEqual(c.post(LIST, self.body(items=[{"item_type": "course", "course_id": 999999}]), format="json").status_code, 400)
        self.assertEqual(c.post(LIST, self.body(status="nope"), format="json").status_code, 400)
        detail = f"{LIST}{self.program.pk}/"
        self.assertEqual(c.patch(detail, {"slug": "other"}, format="json").status_code, 400)

    def test_duplicate_slug_conflict(self):
        r = self.as_user(self.staff).post(LIST, self.body(slug="p1"), format="json")
        self.assertEqual(r.status_code, 409)

    def test_items_locked_after_enrollment(self):
        ProgramEnrollment.objects.create(user=self.user, program=self.program)
        detail = f"{LIST}{self.program.pk}/"
        r = self.as_user(self.staff).patch(detail, {"items": []}, format="json")
        self.assertEqual(r.status_code, 409)
