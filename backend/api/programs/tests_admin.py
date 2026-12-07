"""P10: staff can add a Program with inline items in /admin."""
from django.contrib.auth import get_user_model

from api.programs.models import Program
from api.programs.tests import Base

User = get_user_model()


class AdminAddTests(Base):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_superuser(email="staff@t.com", password="Str0ng-Test-Pass!42")
        self.client.force_login(self.staff)

    def test_add_page_200_with_en_ar_status_and_items(self):
        r = self.client.get("/django-admin/programs/program/add/")
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        for name in ("title_en", "title_ar", "description_en", "description_ar", "status", "items-TOTAL_FORMS"):
            self.assertIn(name, html)

    def test_anonymous_gets_404(self):
        self.client.logout()
        # Public request: nginx adds X-Forwarded-For, so it must not reach the admin.
        r = self.client.get("/django-admin/programs/program/add/", HTTP_X_FORWARDED_FOR="203.0.113.9")
        self.assertEqual(r.status_code, 404)

    def test_staff_creates_program_with_inline_item(self):
        data = {
            "slug": "new-diploma",
            "kind": "diploma",
            "title_en": "New Diploma",
            "title_ar": "دبلوم جديد",
            "description_en": "d",
            "description_ar": "و",
            "outcomes": "[]",
            "level": "",
            "duration_hours": "10",
            "status": "published",
            "access_mode": "free",
            "completion_rules": "{}",
            "items-TOTAL_FORMS": "1",
            "items-INITIAL_FORMS": "0",
            "items-MIN_NUM_FORMS": "0",
            "items-MAX_NUM_FORMS": "1000",
            "items-0-order": "0",
            "items-0-item_type": "course",
            "items-0-course": str(self.courses[0].id),
            "items-0-required": "on",
            "items-0-unlock_rule": "",
        }
        r = self.client.post("/django-admin/programs/program/add/", data)
        self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["adminform"].form.errors)
        p = Program.objects.get(slug="new-diploma")
        self.assertEqual((p.status, p.title_ar), ("published", "دبلوم جديد"))
        self.assertEqual(p.items.count(), 1)
