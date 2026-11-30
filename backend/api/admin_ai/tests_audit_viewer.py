"""ADM-05: audit log list filters, validation and permissions."""

from datetime import datetime, timezone as dt_tz

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog

User = get_user_model()
URL = "/api/v1/admin/audit-log/"
PASSWORD = "Str0ng-Test-Pass!42"


class AuditViewerTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="staff@t.com", password=PASSWORD, is_staff=True)
        self.other = User.objects.create_user(email="other@t.com", password=PASSWORD, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.old = self._row(self.staff, "create", "Course", "Intro to SQL", datetime(2026, 11, 1, 12, tzinfo=dt_tz.utc))
        self.mid = self._row(self.other, "update", "Bundle", "Starter pack", datetime(2026, 11, 10, 12, tzinfo=dt_tz.utc))
        self.new = self._row(self.staff, "delete", "Course", "Old course", datetime(2026, 11, 20, 12, tzinfo=dt_tz.utc))
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def _row(self, user, action, model, repr_, when):
        row = AdminAuditLog.objects.create(user=user, action=action, model_name=model, object_repr=repr_)
        # created_at is auto_now_add and the manager refuses update(), so use the plain base manager.
        AdminAuditLog._base_manager.filter(pk=row.pk).update(created_at=when)
        return row

    def _ids(self, **params):
        r = self.client.get(URL, params)
        self.assertEqual(r.status_code, 200, r.content)
        return [e["id"] for e in r.json()["results"]]

    def test_anonymous_and_non_staff_refused(self):
        self.assertIn(APIClient().get(URL).status_code, (401, 403))
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_no_filter_returns_all_newest_first(self):
        self.assertEqual(self._ids(), [self.new.id, self.mid.id, self.old.id])

    def test_actor_by_id_and_by_email(self):
        self.assertEqual(self._ids(actor=self.other.id), [self.mid.id])
        self.assertEqual(self._ids(actor="other@"), [self.mid.id])

    def test_action_model_and_search(self):
        self.assertEqual(self._ids(action="update"), [self.mid.id])
        self.assertEqual(self._ids(model="Course"), [self.new.id, self.old.id])
        self.assertEqual(self._ids(search="starter"), [self.mid.id])

    def test_date_range_includes_both_ends(self):
        self.assertEqual(self._ids(date_from="2026-11-10"), [self.new.id, self.mid.id])
        self.assertEqual(self._ids(date_to="2026-11-10"), [self.mid.id, self.old.id])
        self.assertEqual(self._ids(date_from="2026-11-10", date_to="2026-11-10"), [self.mid.id])

    def test_filters_combine(self):
        self.assertEqual(self._ids(actor="staff@", model="Course", date_from="2026-11-15"), [self.new.id])

    def test_bad_input_is_400(self):
        for params in (
            {"date_from": "2026-13-45"},
            {"date_to": "yesterday"},
            {"date_from": "2026-11-20", "date_to": "2026-11-01"},
            {"page": "abc"},
            {"page_size": "x"},
            {"user_id": "abc"},
        ):
            self.assertEqual(self.client.get(URL, params).status_code, 400, params)

    def test_pagination(self):
        data = self.client.get(URL, {"page_size": 2, "page": 2}).json()
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["total_pages"], 2)
        self.assertEqual([e["id"] for e in data["results"]], [self.old.id])
