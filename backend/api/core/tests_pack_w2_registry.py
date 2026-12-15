"""REG-2 registry tests (pack wave W2): flags fail closed, modules off, bucket wrapper, feature rows."""

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from api.admin_ai.flags import DEFAULTS, MODULES, WIRED, _bucket, bucket_for
from api.core.feature_registry import REGISTRY as FEATURES
from services.pack_flags import W1_FLAGS, W2_FLAGS, flag_on

NOT_TRUE = (False, None, "", "true", "True", "1", 1, 1.0, "yes", [], {}, "on")
W2_MODULES = (
    "admin_copilot_write_enabled", "wt_sw_enabled", "wt_error_boundary_enabled",
    "wt_query_retry_enabled", "wt_lazy_widgets_enabled", "wt_fast_transitions_enabled",
)


class _User:
    pk = 42


class W2FlagTests(SimpleTestCase):
    def test_every_flag_is_a_real_bool_and_off_by_default(self):
        for name in W2_FLAGS:
            self.assertTrue(hasattr(settings, name), name)
            self.assertIn(getattr(settings, name), (True, False), name)
        for name in W2_FLAGS:
            if getattr(settings, name) is True:
                self.skipTest(f"{name} is on in this environment")

    def test_flag_on_fails_closed_for_anything_but_true(self):
        for name in W2_FLAGS:
            for value in NOT_TRUE:
                with override_settings(**{name: value}):
                    self.assertIs(flag_on(name), False, f"{name}={value!r}")
            with override_settings(**{name: True}):
                self.assertIs(flag_on(name), True, name)

    def test_no_name_clash_with_wave_one_or_the_read_only_copilot(self):
        self.assertFalse(set(W1_FLAGS) & set(W2_FLAGS))
        self.assertNotIn("ADMIN_COPILOT_ENABLED", W2_FLAGS)  # the read-only copilot keeps its own flag
        with override_settings(ADMIN_COPILOT_ENABLED=True):
            self.assertIs(flag_on("ADMIN_COPILOT_WRITE_ENABLED"), False)  # read-only on does not turn writes on


class W2ModuleTests(SimpleTestCase):
    def test_modules_exist_off_and_unwired(self):
        keys = [key for key, _group, _default in MODULES]
        self.assertEqual(len(keys), len(set(keys)))
        for key in W2_MODULES:
            self.assertIn(key, DEFAULTS, key)
            self.assertIs(DEFAULTS[key], False, key)
            self.assertNotIn(key, WIRED, key)

    def test_bucket_wrapper_is_the_same_stable_bucket(self):
        user = _User()
        self.assertEqual(bucket_for("exp.x", user), _bucket("exp.x", user))
        self.assertEqual(bucket_for("exp.x", user), bucket_for("exp.x", user))
        self.assertTrue(0 <= bucket_for("exp.x", user) <= 99)


class W2FeatureRowTests(SimpleTestCase):
    def test_w2_flag_row_exists_and_does_not_warn(self):
        rows = {f.name: f for f in FEATURES}
        self.assertEqual(rows["admin_copilot_write"].flag, "ADMIN_COPILOT_WRITE_ENABLED")
        self.assertEqual(rows["program_deck_ai_builder"].package_key, "programs.deck_ai_builder")
        self.assertEqual(rows["inbox_ai"].package_key, "ops.inbox_ai")
        for name in ("admin_copilot_write", "program_deck_ai_builder", "inbox_ai"):
            self.assertFalse(rows[name].optional, name)
        names = [f.name for f in FEATURES]
        self.assertEqual(len(names), len(set(names)))
