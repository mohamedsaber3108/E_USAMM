"""ADM-05: AdminAuditLog is insert-only at the app level, read-only in Django admin."""

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase

from api.core.audit import record
from api.core.models import AdminAuditLog, AuditLogImmutableError

User = get_user_model()


class InsertOnlyTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="a@t.com", password="Str0ng-Test-Pass!42", is_staff=True)
        self.row = AdminAuditLog.objects.create(user=self.user, action="create", model_name="Course")

    def test_create_works(self):
        self.assertEqual(AdminAuditLog.objects.count(), 1)

    def test_save_of_existing_row_refused(self):
        self.row.action = "delete"
        with self.assertRaises(AuditLogImmutableError):
            self.row.save()
        self.assertEqual(AdminAuditLog.objects.get(pk=self.row.pk).action, "create")

    def test_delete_of_row_refused(self):
        with self.assertRaises(AuditLogImmutableError):
            self.row.delete()
        self.assertEqual(AdminAuditLog.objects.count(), 1)

    def test_queryset_update_delete_bulk_update_refused(self):
        with self.assertRaises(AuditLogImmutableError):
            AdminAuditLog.objects.all().update(action="x")
        with self.assertRaises(AuditLogImmutableError):
            AdminAuditLog.objects.filter(pk=self.row.pk).delete()
        with self.assertRaises(AuditLogImmutableError):
            AdminAuditLog.objects.bulk_update([self.row], ["action"])
        self.assertEqual(AdminAuditLog.objects.get(pk=self.row.pk).action, "create")

    def test_deleting_a_user_keeps_the_row_with_no_user(self):
        self.user.delete()
        self.row.refresh_from_db()
        self.assertIsNone(self.row.user)

    def test_django_admin_has_no_add_change_delete(self):
        model_admin = admin.site._registry[AdminAuditLog]
        request = RequestFactory().get("/")
        request.user = User.objects.create_user(
            email="root@t.com", password="Str0ng-Test-Pass!42", is_staff=True, is_superuser=True
        )
        self.assertFalse(model_admin.has_add_permission(request))
        self.assertFalse(model_admin.has_change_permission(request, self.row))
        self.assertFalse(model_admin.has_delete_permission(request, self.row))
        self.assertTrue(model_admin.has_view_permission(request))


class RecordTests(TestCase):
    def test_record_writes_a_row_and_trims_repr(self):
        row = record(None, "create", "Course", 7, "x" * 300, {"a": 1})
        self.assertEqual(row.object_id, "7")
        self.assertEqual(len(row.object_repr), 200)
        self.assertEqual(row.changes, {"a": 1})

    def test_old_call_signature_leaves_new_fields_empty(self):
        row = record(None, "create", "Course", 1, "x", {}, None, True)
        row.refresh_from_db()
        for name in ("reason", "correlation_id", "user_agent", "approval_id"):
            self.assertIsNone(getattr(row, name))

    def test_new_fields_are_stored_and_still_insert_only(self):
        row = record(None, "update", "Course", 2, reason="typo fix", correlation_id="c-1",
                     user_agent="u" * 400, approval_id="ap-9")
        row.refresh_from_db()
        self.assertEqual(row.reason, "typo fix")
        self.assertEqual(row.correlation_id, "c-1")
        self.assertEqual(len(row.user_agent), 300)
        self.assertEqual(row.approval_id, "ap-9")
        row.reason = "changed"
        with self.assertRaises(AuditLogImmutableError):
            row.save()

    def test_long_reason_is_trimmed_to_500(self):
        row = record(None, "update", "Course", 3, reason="r" * 900)
        row.refresh_from_db()
        self.assertEqual(len(row.reason), 500)

    def test_long_correlation_and_approval_ids_are_trimmed_to_64(self):
        row = record(None, "update", "Course", 4, correlation_id="c" * 100,
                     approval_id="a" * 100)
        row.refresh_from_db()
        self.assertEqual(len(row.correlation_id), 64)
        self.assertEqual(len(row.approval_id), 64)

    def test_strict_raises_and_best_effort_returns_none(self):
        with self.assertRaises(Exception):
            record(object(), "create", "Course", strict=True)
        self.assertIsNone(record(object(), "create", "Course", strict=False))
