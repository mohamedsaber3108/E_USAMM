"""REG-3 registry tests (pack wave W3): flags fail closed, modules off, feature rows, cron stubs."""

from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from api.admin_ai.flags import DEFAULTS, MODULES, WIRED
from api.core.feature_registry import REGISTRY as FEATURES
from services.pack_flags import W1_FLAGS, W1_WT_FLAGS, W2_FLAGS, W3_FLAGS, flag_on
from tasks import mail_digest, mailbox_scheduled_sends

NOT_TRUE = (False, None, "", "true", "True", "1", 1, 1.0, "yes", [], {}, "on")
PLAN_NAMES = (  # exactly as PACK-BUILD-ADR section 12 names them for wave W3
    "WT_PAGE_TITLES_ENABLED", "WT_NESTING_FIX_ENABLED", "WT_LIVE_REGIONS_ENABLED",
    "WT_MOTION_DATA_ENABLED", "WT_SEARCH_V2_ENABLED", "WT_TARGET_SIZE_ENABLED", "WT_AUTH_FLOW_ENABLED",
)


class W3FlagTests(SimpleTestCase):
    def test_names_match_the_plan(self):
        self.assertEqual(set(W3_FLAGS), set(PLAN_NAMES))
        self.assertEqual(len(W3_FLAGS), len(set(W3_FLAGS)))

    def test_every_flag_is_a_real_bool_and_off_by_default(self):
        for name in W3_FLAGS:
            self.assertTrue(hasattr(settings, name), name)
            self.assertIn(getattr(settings, name), (True, False), name)
            self.assertIsNot(getattr(settings, name), True, f"{name} is on by default")

    def test_flag_on_fails_closed_for_anything_but_true(self):
        for name in W3_FLAGS:
            for value in NOT_TRUE:
                with override_settings(**{name: value}):
                    self.assertIs(flag_on(name), False, f"{name}={value!r}")
            with override_settings(**{name: True}):
                self.assertIs(flag_on(name), True, name)

    def test_no_clash_with_other_waves(self):
        self.assertFalse(set(W3_FLAGS) & (set(W1_FLAGS) | set(W1_WT_FLAGS) | set(W2_FLAGS)))

    def test_modules_exist_off_and_unwired(self):
        for name in W3_FLAGS:
            key = name.lower()
            self.assertIn(key, DEFAULTS, key)
            self.assertIs(DEFAULTS[key], False, key)
            self.assertNotIn(key, WIRED, key)
        keys = [key for key, _group, _default in MODULES]
        self.assertEqual(len(keys), len(set(keys)))

    def test_feature_rows_exist_and_do_not_warn(self):
        rows = {f.flag: f for f in FEATURES if f.flag}
        for name in W3_FLAGS:
            self.assertIn(name, rows, name)
            self.assertFalse(rows[name].optional, name)
        names = [f.name for f in FEATURES]
        self.assertEqual(len(names), len(set(names)))


class W3CronTests(SimpleTestCase):
    def test_cron_lines_are_registered_once(self):
        lines = {task: schedule for schedule, task in settings.CRONJOBS}
        self.assertIn("tasks.mail_digest.run_daily_digest", lines)
        self.assertIn("tasks.mailbox_scheduled_sends.run_scheduled_sends", lines)
        tasks = [task for _schedule, task in settings.CRONJOBS]
        self.assertEqual(len(tasks), len(set(tasks)))

    def test_every_cron_target_is_importable(self):
        import importlib

        for _schedule, task in settings.CRONJOBS:
            module, _, func = task.rpartition(".")
            self.assertTrue(callable(getattr(importlib.import_module(module), func)), task)

    def test_stubs_return_at_once_while_module_is_off(self):
        for mod, func in ((mail_digest, mail_digest.run_daily_digest),
                          (mailbox_scheduled_sends, mailbox_scheduled_sends.run_scheduled_sends)):
            with mock.patch.object(mod, "is_enabled", return_value=False) as probe:
                self.assertEqual(func(), {"skipped": "module_off"})
                probe.assert_called_once_with(mod.MODULE)

    def test_stubs_fail_closed_when_lookup_errors(self):
        for mod, func in ((mail_digest, mail_digest.run_daily_digest),
                          (mailbox_scheduled_sends, mailbox_scheduled_sends.run_scheduled_sends)):
            with mock.patch.object(mod, "is_enabled", side_effect=RuntimeError("db down")):
                self.assertEqual(func(), {"skipped": "module_lookup_failed"})

    def test_stub_modules_are_real_off_modules(self):
        for mod in (mail_digest, mailbox_scheduled_sends):
            self.assertIn(mod.MODULE, DEFAULTS)
            self.assertIs(DEFAULTS[mod.MODULE], False)
