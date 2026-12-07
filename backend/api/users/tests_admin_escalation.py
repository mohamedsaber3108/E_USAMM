"""T-32: admin escalation paths (fixtures only, no network).

Covers the audit fail-closed rule on the API route that sets is_staff or
is_active, the Django admin limits for staff who hold change_user or
change_group, and the audit client address.
"""
from unittest import mock

from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import override_settings, RequestFactory, TestCase
from rest_framework.test import APIClient

from api.admin_ai.views import _audit_log
from api.core.audit import audit_client_ip
from api.core.models import AdminAuditLog

User = get_user_model()


def _perm(codename, app="users"):
    return Permission.objects.get(content_type__app_label=app, codename=codename)


class AdminEscalationBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.superuser = User.objects.create_superuser(email="root@test.local", password="pw12345!")
        cls.other_super = User.objects.create_superuser(email="root2@test.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@test.local", password="pw12345!", is_staff=True)
        cls.staff.user_permissions.add(
            _perm("view_user"), _perm("change_user"), _perm("delete_user"))
        cls.group_staff = User.objects.create_user(email="gstaff@test.local", password="pw12345!", is_staff=True)
        cls.group_staff.user_permissions.add(
            _perm("view_group", "auth"), _perm("change_group", "auth"),
            _perm("add_group", "auth"), _perm("delete_group", "auth"))
        cls.learner = User.objects.create_user(email="learner@test.local", password="pw12345!")
        cls.group = Group.objects.create(name="Fixture group")

    def login(self, user):
        self.client.force_login(User.objects.get(pk=user.pk))


class ApiAuditFailClosed(AdminEscalationBase):
    """AdminUserDetailView PATCH is the only API route that writes is_staff / is_active."""

    def _patch(self, body, **extra):
        client = APIClient(raise_request_exception=False)
        client.force_authenticate(user=User.objects.get(pk=self.superuser.pk))
        return client.patch(f"/api/v1/admin/users/{self.learner.id}/", body, format="json", **extra)

    def test_change_and_audit_row_are_written_together(self):
        resp = self._patch({"is_staff": True}, HTTP_X_REAL_IP="203.0.113.7")
        self.assertEqual(resp.status_code, 200)
        self.learner.refresh_from_db()
        self.assertTrue(self.learner.is_staff)
        row = AdminAuditLog.objects.get(model_name="User", object_id=str(self.learner.id))
        self.assertEqual(row.changes["is_staff"], {"from": False, "to": True})
        self.assertEqual(row.ip_address, "203.0.113.7")

    def test_audit_failure_rolls_back_and_returns_500(self):
        with mock.patch.object(AdminAuditLog.objects, "create", side_effect=RuntimeError("audit down")):
            resp = self._patch({"is_staff": True, "is_active": False})
        self.assertEqual(resp.status_code, 500)
        self.learner.refresh_from_db()
        self.assertFalse(self.learner.is_staff)
        self.assertTrue(self.learner.is_active)

    def test_string_false_does_not_set_the_flag(self):
        resp = self._patch({"is_staff": "false"})
        self.assertEqual(resp.status_code, 200)
        self.learner.refresh_from_db()
        self.assertFalse(self.learner.is_staff)

    def test_non_boolean_value_is_rejected(self):
        for bad in ("yes", 1, None, [], "0"):
            resp = self._patch({"is_staff": bad})
            self.assertEqual(resp.status_code, 400, bad)
        self.learner.refresh_from_db()
        self.assertFalse(self.learner.is_staff)

    def test_ai_audit_stays_best_effort(self):
        with mock.patch.object(AdminAuditLog.objects, "create", side_effect=RuntimeError("audit down")):
            _audit_log(self.superuser, "ai_plan_course", "Course", changes={"a": 1})  # must not raise


class AuditClientIp(TestCase):
    def _req(self, **meta):
        return RequestFactory().get("/", **meta)

    @override_settings(TRUSTED_PROXY_IPS=["10.0.0.1"])  # X-Real-IP counts only from the proxy
    def test_uses_x_real_ip_not_forwarded_for(self):
        req = self._req(HTTP_X_REAL_IP="198.51.100.9", HTTP_X_FORWARDED_FOR="6.6.6.6, 198.51.100.9",
                        REMOTE_ADDR="10.0.0.1")
        self.assertEqual(audit_client_ip(req), "198.51.100.9")

    def test_falls_back_to_remote_addr_and_ignores_forwarded_for(self):
        req = self._req(HTTP_X_FORWARDED_FOR="6.6.6.6", REMOTE_ADDR="10.0.0.1")
        self.assertEqual(audit_client_ip(req), "10.0.0.1")

    def test_invalid_real_ip_is_ignored(self):
        req = self._req(HTTP_X_REAL_IP="not-an-ip", REMOTE_ADDR="10.0.0.1")
        self.assertEqual(audit_client_ip(req), "10.0.0.1")

    def test_no_request(self):
        self.assertIsNone(audit_client_ip(None))


class DjangoAdminUserLimits(AdminEscalationBase):
    def _form_fields(self, user, obj):
        req = RequestFactory().get("/")
        req.user = User.objects.get(pk=user.pk)
        ma = admin.site._registry[User]
        return set(ma.get_form(req, obj).base_fields)

    def test_staff_cannot_edit_the_five_rights_fields(self):
        fields = self._form_fields(self.staff, self.learner)
        for name in ("is_active", "is_staff", "is_superuser", "groups", "user_permissions", "password"):
            self.assertNotIn(name, fields)

    def test_staff_cannot_change_email_of_staff_or_normal_user(self):
        self.login(self.staff)
        for target in (self.group_staff, self.learner):
            old = target.email
            self.assertNotIn("email", self._form_fields(self.staff, target))
            self.client.post(f"/django-admin/users/user/{target.pk}/change/",
                             {"email": "evil@test.local", "first_name": "x", "last_name": "y"})
            target.refresh_from_db()
            self.assertEqual(target.email, old)

    def test_superuser_can_edit_email(self):
        self.assertIn("email", self._form_fields(self.superuser, self.learner))

    def test_permission_is_not_registered_in_admin(self):
        self.assertNotIn(Permission, admin.site._registry)

    def test_superuser_can_edit_the_rights_fields(self):
        fields = self._form_fields(self.superuser, self.learner)
        for name in ("is_active", "is_staff", "is_superuser", "groups", "user_permissions"):
            self.assertIn(name, fields)

    def test_promote_actions_hidden_for_staff_visible_for_superuser(self):
        # Staff cannot reach the page at all now (404). The ModelAdmin still hides the actions.
        self.login(self.staff)
        self.assertEqual(self.client.get("/django-admin/users/user/").status_code, 302)
        req = RequestFactory().get("/")
        req.user = User.objects.get(pk=self.staff.pk)
        staff_actions = set(admin.site._registry[User].get_actions(req))
        for name in ("make_instructor", "make_content_manager", "activate_users"):
            self.assertNotIn(name, staff_actions)
        self.login(self.superuser)
        resp = self.client.get("/django-admin/users/user/")
        names = {a for a, _ in resp.context["action_form"].fields["action"].choices}
        for name in ("make_instructor", "make_content_manager", "activate_users"):
            self.assertIn(name, names)

    def test_staff_posting_a_promote_action_directly_changes_nothing(self):
        self.login(self.staff)
        for name in ("make_instructor", "make_content_manager", "activate_users"):
            self.client.post("/django-admin/users/user/", {
                "action": name, "_selected_action": [self.learner.pk], "index": 0})
        self.learner.refresh_from_db()
        self.assertFalse(self.learner.is_staff)
        self.assertFalse(self.learner.groups.exists())

    def test_superuser_promote_action_works(self):
        self.login(self.superuser)
        self.client.post("/django-admin/users/user/", {
            "action": "make_instructor", "_selected_action": [self.learner.pk], "index": 0})
        self.learner.refresh_from_db()
        self.assertTrue(self.learner.is_staff)
        self.assertTrue(self.learner.groups.filter(name="Instructor").exists())

    def test_staff_cannot_open_or_change_a_superuser_row(self):
        self.login(self.staff)
        url = f"/django-admin/users/user/{self.other_super.pk}/change/"
        self.assertEqual(self.client.post(url, {"email": "evil@test.local"}).status_code, 302)
        self.other_super.refresh_from_db()
        self.assertEqual(self.other_super.email, "root2@test.local")

    def test_staff_cannot_open_a_normal_user_row(self):
        # Old rule: staff with change_user could open it. New rule: staff are sent to the login page.
        self.login(self.staff)
        resp = self.client.get(f"/django-admin/users/user/{self.learner.pk}/change/")
        self.assertEqual(resp.status_code, 302)

    def test_staff_cannot_delete_a_superuser_row_single(self):
        self.login(self.staff)
        resp = self.client.post(f"/django-admin/users/user/{self.other_super.pk}/delete/", {"post": "yes"})
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.filter(pk=self.other_super.pk).exists())

    def test_staff_cannot_bulk_delete_a_superuser_row(self):
        self.login(self.staff)
        self.client.post("/django-admin/users/user/", {
            "action": "delete_selected", "_selected_action": [self.other_super.pk], "post": "yes"})
        self.assertTrue(User.objects.filter(pk=self.other_super.pk).exists())

    def test_staff_cannot_bulk_delete_a_normal_user(self):
        # Staff are blocked at the door now, so even a normal user row stays.
        self.login(self.staff)
        self.client.post("/django-admin/users/user/", {
            "action": "delete_selected", "_selected_action": [self.learner.pk], "post": "yes"})
        self.assertTrue(User.objects.filter(pk=self.learner.pk).exists())

    def test_staff_password_change_page_for_a_superuser_is_refused(self):
        # This project's UserAdmin has no password page, so there is nothing to
        # post to: Django's catch-all bounces /<id>/password/ to the list page.
        # What must hold is that the hash is unchanged. The password field is
        # also read-only for non-superusers (see the form fields test), and the
        # change page itself is 403 on a superuser row (see the row test).
        self.login(self.staff)
        before = User.objects.get(pk=self.other_super.pk).password
        url = f"/django-admin/users/user/{self.other_super.pk}/password/"
        resp = self.client.post(
            url, {"password1": "NewPass-12345", "password2": "NewPass-12345"}, follow=True)
        self.assertIn(resp.status_code, (200, 403, 404))  # 200 = bounced to the list page
        self.assertEqual(User.objects.get(pk=self.other_super.pk).password, before)

    def test_superuser_can_change_and_delete_a_superuser_row(self):
        self.login(self.superuser)
        url = f"/django-admin/users/user/{self.other_super.pk}/change/"
        self.assertEqual(self.client.get(url).status_code, 200)
        resp = self.client.post(f"/django-admin/users/user/{self.other_super.pk}/delete/", {"post": "yes"})
        self.assertEqual(resp.status_code, 302)
        self.assertFalse(User.objects.filter(pk=self.other_super.pk).exists())
        self.assertTrue(LogEntry.objects.filter(object_id=str(self.other_super.pk)).exists())


class DjangoAdminGroupLimits(AdminEscalationBase):
    def test_staff_with_change_group_cannot_add_a_permission_to_a_group(self):
        self.group_staff.groups.add(self.group)
        self.login(self.group_staff)
        url = f"/django-admin/auth/group/{self.group.pk}/change/"
        resp = self.client.post(url, {"name": self.group.name, "permissions": [_perm("delete_user").pk]})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.group.permissions.count(), 0)

    def test_staff_cannot_see_add_or_delete_groups(self):
        self.login(self.group_staff)
        self.assertEqual(self.client.get("/django-admin/auth/group/").status_code, 302)
        self.assertEqual(self.client.get("/django-admin/auth/group/add/").status_code, 302)
        resp = self.client.post(f"/django-admin/auth/group/{self.group.pk}/delete/", {"post": "yes"})
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Group.objects.filter(pk=self.group.pk).exists())

    def test_superuser_can_add_a_permission_to_a_group(self):
        self.login(self.superuser)
        url = f"/django-admin/auth/group/{self.group.pk}/change/"
        resp = self.client.post(url, {"name": self.group.name, "permissions": [_perm("delete_user").pk]})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.group.permissions.count(), 1)
