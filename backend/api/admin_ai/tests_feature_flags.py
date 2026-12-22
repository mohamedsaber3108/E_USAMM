"""T-11c feature flags: staff read, superuser write with reason, audit entry, fail closed."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.db.models.query import QuerySet
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.flags import is_enabled
from api.admin_ai.models import FeatureFlag
from api.core.models import AdminAuditLog

User = get_user_model()
URL = "/api/v1/admin/feature-flags/"
PASSWORD = "Str0ng-Test-Pass!42"


class FeatureFlagTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="staff@t.com", password=PASSWORD, is_staff=True)
        self.root = User.objects.create_user(
            email="root@t.com", password=PASSWORD, is_staff=True, is_superuser=True
        )
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        self.client = APIClient()

    def _set(self, **body):
        return self.client.post(URL, body, format="json")

    def test_anonymous_and_learner_refused(self):
        self.assertIn(self.client.get(URL).status_code, (401, 403))
        self.client.force_authenticate(self.learner)
        self.assertEqual(self.client.get(URL).status_code, 403)
        self.assertEqual(self._set(key="courses", enabled=False, reason="x").status_code, 403)

    def test_staff_reads_defaults_but_cannot_write(self):
        self.client.force_authenticate(self.staff)
        mods = self.client.get(URL).json()["modules"]
        # entitlements.enforce (P13B) and learning_events (P03) start off.
        off = ("entitlements.enforce", "entitlements.course_access", "learning_events", "pricing.packages_public",
               "reminder_policy", "achievement_rules", "learner_insights",
               "masar.programs", "masar.staff_assistant", "admin_session_list", "integrations_rotation",
               "kb.embeddings", "kb.url_fetch")
        ops = {"ops_live_tracking_enabled", "ops_learner_360_enabled", "ops_segments_enabled",
               "ops_mailboxes_enabled", "ops_automations_enabled", "ops_inbox_enabled",
               "ops_approvals_enabled", "people_import_enabled", "users_bulk_enabled",
               "admin_access_enabled"}
        # Every Learner Ops nav flag is listed, so it can be switched, and starts off.
        ops |= {"ops_campaigns_enabled", "ops_funnels_enabled"}  # REG-1 (W1)
        self.assertEqual({m["key"] for m in mods if m["group"] == "ops"}, ops)
        self.assertFalse(any(m["enabled"] for m in mods if m["key"] in ops))
        off += tuple(ops)
        off += ("programs_builder_enabled", "live_decks_enabled", "promo_partner_attribution_enabled",
                "admin_language_enabled")  # REG-1 (W1), off and not read by code yet
        off += ("admin_copilot_write_enabled", "wt_sw_enabled", "wt_error_boundary_enabled", "wt_query_retry_enabled",
                "wt_lazy_widgets_enabled", "wt_fast_transitions_enabled")  # REG-2 (W2), off and not read by code yet
        off += ("wt_seo_shell_enabled", "wt_type_scale_enabled", "wt_font_preload_enabled",
                "wt_share_assets_enabled", "wt_button_cursor_enabled")  # REG-1b (W1 WT), off and not read by code yet
        off += ("wt_page_titles_enabled", "wt_nesting_fix_enabled", "wt_live_regions_enabled", "wt_motion_data_enabled",
                "wt_search_v2_enabled", "wt_target_size_enabled", "wt_auth_flow_enabled")  # REG-3 (W3 WT), off and not read by code yet
        off += ("ink_story_enabled",)  # P27-09 (C2): the sidebar switch for ink stories, off
        self.assertTrue(all(m["enabled"] for m in mods if m["key"] not in off))
        self.assertFalse(next(m for m in mods if m["key"] == "learning_events")["enabled"])
        self.assertFalse(next(m for m in mods if m["key"] == "entitlements.enforce")["enabled"])
        self.assertTrue(all(m["enforced"] is False for m in mods))
        self.assertIn("courses", [m["key"] for m in mods])
        self.assertEqual(self._set(key="courses", enabled=False, reason="x").status_code, 403)
        self.assertFalse(FeatureFlag.objects.exists())

    def test_each_module_says_whether_code_reads_it(self):
        self.client.force_authenticate(self.staff)
        mods = self.client.get(URL).json()["modules"]
        self.assertTrue(all(isinstance(m["wired"], bool) for m in mods))
        self.assertEqual(
            [m["key"] for m in mods if m["wired"]],
            ["kb.embeddings", "kb.url_fetch", "entitlements.course_access", "learning_events",
             "reminder_policy", "achievement_rules", "learner_insights", "admin_session_list",
             "integrations_rotation", "masar.programs"],
        )
        self.assertIn("courses", [m["key"] for m in mods if not m["wired"]])

    def test_superuser_turns_module_off_and_audit_entry_exists(self):
        self.client.force_authenticate(self.root)
        res = self._set(key="bundles", enabled=False, reason="Prices not ready")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(is_enabled("bundles"))
        self.assertTrue(is_enabled("courses"))
        entry = AdminAuditLog.objects.get(model_name="FeatureFlag")
        self.assertEqual(entry.user, self.root)
        self.assertEqual(entry.changes["before"], True)
        self.assertEqual(entry.changes["after"], False)
        self.assertEqual(entry.changes["reason"], "Prices not ready")

    def test_turn_back_on_keeps_one_row(self):
        self.client.force_authenticate(self.root)
        self._set(key="bundles", enabled=False, reason="off")
        self._set(key="bundles", enabled=True, reason="on again")
        self.assertTrue(is_enabled("bundles"))
        self.assertEqual(FeatureFlag.objects.filter(key="bundles").count(), 1)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="FeatureFlag").count(), 2)

    def test_bad_input_refused_and_nothing_saved(self):
        self.client.force_authenticate(self.root)
        bad = [
            dict(key="nope", enabled=False, reason="x"),
            dict(key="courses", enabled="no", reason="x"),
            dict(key="courses", enabled=False),
            dict(key="courses", enabled=False, reason="   "),
            dict(key="courses", enabled=False, reason="x" * 201),
        ]
        for body in bad:
            self.assertEqual(self._set(**body).status_code, 400, body)
        self.assertEqual(self.client.post(URL, [1], format="json").status_code, 400)
        self.assertFalse(FeatureFlag.objects.exists())
        self.assertFalse(AdminAuditLog.objects.filter(model_name="FeatureFlag").exists())

    def test_unknown_key_is_off(self):
        self.assertFalse(is_enabled("not_a_module"))

    def test_audit_failure_leaves_switch_unchanged(self):
        self.client.force_authenticate(self.root)
        with mock.patch.object(AdminAuditLog.objects, "create", side_effect=RuntimeError("audit down")):
            with self.assertRaises(RuntimeError):
                self._set(key="courses", enabled=False, reason="test")
        self.assertFalse(FeatureFlag.objects.filter(key="courses").exists())
        self.assertTrue(is_enabled("courses"))

    def test_audit_keeps_old_reason_and_response_has_note(self):
        self.client.force_authenticate(self.root)
        self._set(key="practice", enabled=False, reason="first")
        res = self._set(key="practice", enabled=True, reason="second")
        self.assertEqual(res.status_code, 200)
        self.assertIn("recorded only", res.json()["note"])
        last = AdminAuditLog.objects.filter(model_name="FeatureFlag").order_by("-id").first()
        self.assertEqual(last.changes["before_reason"], "first")
        self.assertEqual(last.changes["reason"], "second")
        self.assertFalse(last.changes["before"])
        self.assertIn("recorded only", self.client.get(URL).json()["note"])

    def test_first_save_race_second_writer_gets_200(self):
        # Simulates the race in one thread: it drives get_or_create's IntegrityError
        # re-read path. It does not run two real writers (SQLite has no row locks).
        # Another admin already inserted the row (enabled=False), but our first
        # lookup does not see it. The insert hits the unique key.
        FeatureFlag.objects.create(key="bundles", enabled=False, reason="other admin")
        real_get = QuerySet.get
        calls = {"n": 0}

        def blind_first_get(qs, *args, **kwargs):
            if qs.model is FeatureFlag and calls["n"] == 0:
                calls["n"] += 1
                raise FeatureFlag.DoesNotExist()
            return real_get(qs, *args, **kwargs)

        self.client.force_authenticate(self.root)
        with mock.patch.object(QuerySet, "get", blind_first_get):
            res = self._set(key="bundles", enabled=True, reason="mine")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(calls["n"], 1)
        self.assertEqual(FeatureFlag.objects.filter(key="bundles").count(), 1)
        row = FeatureFlag.objects.get(key="bundles")
        self.assertTrue(row.enabled)
        self.assertEqual(row.reason, "mine")
        entries = AdminAuditLog.objects.filter(model_name="FeatureFlag")
        self.assertEqual(entries.count(), 1)
        self.assertFalse(entries.get().changes["before"])
        self.assertEqual(entries.get().changes["before_reason"], "other admin")

    def test_first_save_uses_default_as_before(self):
        self.client.force_authenticate(self.root)
        self.assertEqual(self._set(key="courses", enabled=False, reason="r").status_code, 200)
        entry = AdminAuditLog.objects.get(model_name="FeatureFlag")
        self.assertTrue(entry.changes["before"])
        self.assertEqual(entry.changes["before_reason"], "")
