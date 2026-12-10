"""P06-S2-T13: staff session list and end-session. Flag off by default, step-up, audit, enforcement."""
from datetime import timedelta
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.core.models import AdminAuditLog
from api.core.tokens import issue_refresh_token
from api.users import staff_mfa
from api.users.models import StaffSession

User = get_user_model()
PW = "Str0ng-Test-Pass!42"
LIST = "/api/v1/admin/security/sessions/"
ME = "/api/v1/auth/user/"


def end_url(pk):
    return f"/api/v1/admin/security/sessions/{pk}/end/"


def as_session(user):
    """(client, access token) for a fresh sign-in session of `user`."""
    token = issue_refresh_token(user).access_token
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client, token


def turn_on():
    FeatureFlag.objects.update_or_create(key="admin_session_list", defaults={"enabled": True})


class StaffSessionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password=PW)
        cls.staff = User.objects.create_user(email="staff@t.local", password=PW, is_staff=True)
        cls.learner = User.objects.create_user(email="l@t.local", password=PW)

    def _step_up(self, user, token):
        staff_mfa.mark_verified(user, SimpleNamespace(auth=token))

    # --- flag off by default ---
    def test_flag_off_nothing_recorded_and_routes_404_for_superuser(self):
        client, _ = as_session(self.staff)
        self.assertEqual(client.get(ME).status_code, 200)
        self.assertFalse(StaffSession.objects.exists())
        root, _ = as_session(self.root)
        self.assertEqual(root.get(LIST).status_code, 404)

    # --- permission comes before the flag ---
    def test_anon_learner_and_plain_staff_are_refused_even_with_flag_off(self):
        self.assertIn(APIClient().get(LIST).status_code, (401, 403))
        self.assertEqual(as_session(self.learner)[0].get(LIST).status_code, 403)
        self.assertEqual(as_session(self.staff)[0].get(LIST).status_code, 403)
        self.assertEqual(as_session(self.staff)[0].post(end_url(1), {}, format="json").status_code, 403)

    # --- recording and list ---
    def test_staff_requests_are_recorded_and_listed_without_secrets(self):
        turn_on()
        client, _ = as_session(self.staff)
        client.get(ME, HTTP_USER_AGENT="TestBrowser/1.0")
        row = StaffSession.objects.get()
        self.assertEqual(row.user, self.staff)
        self.assertEqual(row.user_agent, "TestBrowser/1.0")
        root, _ = as_session(self.root)
        body = root.get(LIST).json()["results"]
        emails = {r["email"] for r in body}
        self.assertEqual(emails, {"staff@t.local", "root@t.local"})
        keys = set(body[0].keys())
        self.assertEqual(keys, {"id", "user_id", "email", "is_superuser", "created_at", "last_seen_at",
                                "ip_address", "user_agent", "current"})
        self.assertEqual(sum(1 for r in body if r["current"]), 1)

    def test_learner_requests_are_not_recorded(self):
        turn_on()
        as_session(self.learner)[0].get(ME)
        self.assertFalse(StaffSession.objects.exists())

    def test_old_sessions_are_not_listed(self):
        turn_on()
        as_session(self.staff)[0].get(ME)
        StaffSession.objects.update(created_at=timezone.now() - timedelta(hours=13))
        root, _ = as_session(self.root)
        self.assertEqual([r["email"] for r in root.get(LIST).json()["results"]], ["root@t.local"])

    # --- end a session ---
    def _staff_row(self):
        client, token = as_session(self.staff)
        client.get(ME)
        return client, StaffSession.objects.get(user=self.staff)

    def test_end_needs_step_up_even_when_mfa_flag_is_off(self):
        turn_on()
        _, row = self._staff_row()
        root, _ = as_session(self.root)
        r = root.post(end_url(row.pk), {"reason": "lost laptop"}, format="json")
        self.assertEqual(r.status_code, 403)
        row.refresh_from_db()
        self.assertIsNone(row.revoked_at)
        self.assertFalse(AdminAuditLog.objects.filter(model_name="StaffSession").exists())

    def test_end_needs_a_reason(self):
        turn_on()
        _, row = self._staff_row()
        root, token = as_session(self.root)
        self._step_up(self.root, token)
        self.assertEqual(root.post(end_url(row.pk), {}, format="json").status_code, 400)
        self.assertEqual(root.post(end_url(row.pk), {"reason": "  "}, format="json").status_code, 400)

    def test_end_stops_the_session_at_once_and_writes_one_audit_row(self):
        turn_on()
        staff_client, row = self._staff_row()
        root, token = as_session(self.root)
        self._step_up(self.root, token)
        r = root.post(end_url(row.pk), {"reason": "lost laptop"}, format="json")
        self.assertEqual(r.status_code, 200)
        row.refresh_from_db()
        self.assertIsNotNone(row.revoked_at)
        self.assertEqual(row.revoked_by, self.root)
        # the ended session is refused; another session of the same person still works
        self.assertIn(staff_client.get(ME).status_code, (401, 403))
        self.assertEqual(as_session(self.staff)[0].get(ME).status_code, 200)
        audit = AdminAuditLog.objects.get(model_name="StaffSession")
        self.assertEqual(audit.user, self.root)
        self.assertEqual(audit.reason, "lost laptop")
        self.assertEqual(audit.changes["op"], "session_end")
        # a second end is a no-op: still one audit row
        root.post(end_url(row.pk), {"reason": "again"}, format="json")
        self.assertEqual(AdminAuditLog.objects.filter(model_name="StaffSession").count(), 1)
        # no longer listed
        self.assertNotIn(row.pk, [x["id"] for x in root.get(LIST).json()["results"]])

    def test_ended_session_stays_ended_after_the_flag_is_turned_off(self):
        turn_on()
        staff_client, row = self._staff_row()
        root, token = as_session(self.root)
        self._step_up(self.root, token)
        root.post(end_url(row.pk), {"reason": "x"}, format="json")
        FeatureFlag.objects.filter(key="admin_session_list").update(enabled=False)
        self.assertIn(staff_client.get(ME).status_code, (401, 403))

    def test_admin_cannot_end_their_own_current_session(self):
        turn_on()
        root, token = as_session(self.root)
        root.get(ME)
        self._step_up(self.root, token)
        mine = StaffSession.objects.get(user=self.root)
        r = root.post(end_url(mine.pk), {"reason": "x"}, format="json")
        self.assertEqual(r.status_code, 400)
        mine.refresh_from_db()
        self.assertIsNone(mine.revoked_at)

    def test_unknown_session_is_404(self):
        turn_on()
        root, token = as_session(self.root)
        self._step_up(self.root, token)
        self.assertEqual(root.post(end_url(99999), {"reason": "x"}, format="json").status_code, 404)

    def test_step_up_refusal_carries_its_own_code(self):
        turn_on()
        _, row = self._staff_row()
        root, _ = as_session(self.root)
        r = root.post(end_url(row.pk), {"reason": "x"}, format="json")
        self.assertEqual(r.json()["code"], "mfa_step_up_required")

    def test_only_a_super_admin_can_end_a_super_admin_session(self):
        from api.access.models import Grant

        turn_on()
        Grant.objects.create(user=self.staff, code="users.session.delete", granted_by=self.root)
        root_client, root_token = as_session(self.root)
        root_client.get(ME)
        root_row = StaffSession.objects.get(user=self.root)
        helper, token = as_session(self.staff)
        self._step_up(self.staff, token)
        r = helper.post(end_url(root_row.pk), {"reason": "x"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "superuser_required")
        root_row.refresh_from_db()
        self.assertIsNone(root_row.revoked_at)
        self.assertFalse(AdminAuditLog.objects.filter(model_name="StaffSession").exists())
        # the same granted staff can end a plain staff session
        other_client, _ = as_session(self.staff)
        other_client.get(ME)
        other = StaffSession.objects.exclude(pk=root_row.pk).exclude(session_key=token.get("sid")).first()
        self.assertEqual(helper.post(end_url(other.pk), {"reason": "x"}, format="json").status_code, 200)

    # --- idle timeout (setting) ---
    def test_idle_session_is_refused_after_the_idle_setting(self):
        turn_on()
        client, _ = as_session(self.staff)
        self.assertEqual(client.get(ME).status_code, 200)
        StaffSession.objects.update(last_seen_at=timezone.now() - timedelta(minutes=31))
        self.assertIn(client.get(ME).status_code, (401, 403))

    def test_active_session_within_idle_limit_works(self):
        turn_on()
        client, _ = as_session(self.staff)
        client.get(ME)
        StaffSession.objects.update(last_seen_at=timezone.now() - timedelta(minutes=29))
        self.assertEqual(client.get(ME).status_code, 200)

    def test_idle_limit_is_a_setting_and_zero_means_off(self):
        from django.test import override_settings

        turn_on()
        client, _ = as_session(self.staff)
        client.get(ME)
        StaffSession.objects.update(last_seen_at=timezone.now() - timedelta(hours=3))
        with override_settings(ADMIN_SESSION_IDLE_MINUTES=0):
            self.assertEqual(client.get(ME).status_code, 200)
        with override_settings(ADMIN_SESSION_IDLE_MINUTES=120):
            StaffSession.objects.update(last_seen_at=timezone.now() - timedelta(hours=3))
            self.assertIn(client.get(ME).status_code, (401, 403))

    def test_idle_limit_is_not_applied_while_the_flag_is_off(self):
        turn_on()
        client, _ = as_session(self.staff)
        client.get(ME)
        FeatureFlag.objects.filter(key="admin_session_list").update(enabled=False)
        StaffSession.objects.update(last_seen_at=timezone.now() - timedelta(hours=3))
        self.assertEqual(client.get(ME).status_code, 200)

    # --- new-device alert (in-app only) ---
    def test_new_device_gives_an_in_app_notice_but_the_first_session_does_not(self):
        from django.core import mail

        from api.admin_ai.models import AdminNotification

        turn_on()
        a, _ = as_session(self.staff)
        a.get(ME, HTTP_USER_AGENT="Browser-A")
        self.assertFalse(AdminNotification.objects.exists())  # nothing to compare with
        b, _ = as_session(self.staff)
        b.get(ME, HTTP_USER_AGENT="Browser-A")  # same address and browser
        self.assertFalse(AdminNotification.objects.exists())
        c, _ = as_session(self.staff)
        c.get(ME, HTTP_USER_AGENT="Browser-C")
        note = AdminNotification.objects.get()
        self.assertEqual(note.category, "security")
        self.assertIn("staff@t.local", note.body)
        self.assertIn("Browser-C", note.body)
        self.assertEqual(len(mail.outbox), 0)  # no email

    def test_no_notice_while_the_flag_is_off(self):
        from api.admin_ai.models import AdminNotification

        as_session(self.staff)[0].get(ME, HTTP_USER_AGENT="A")
        as_session(self.staff)[0].get(ME, HTTP_USER_AGENT="B")
        self.assertFalse(AdminNotification.objects.exists())

    def test_plain_staff_cannot_end_a_session(self):
        turn_on()
        _, row = self._staff_row()
        other, token = as_session(self.staff)
        self._step_up(self.staff, token)
        self.assertEqual(other.post(end_url(row.pk), {"reason": "x"}, format="json").status_code, 403)
