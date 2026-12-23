"""REG-1b registry tests (W1 website-transformation flags): off by default, fail closed, module off, feature row."""

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from api.admin_ai.flags import DEFAULTS, MODULES, WIRED
from api.core.feature_registry import REGISTRY as FEATURES
from services.pack_flags import W1_FLAGS, W1_WT_FLAGS, W2_FLAGS, flag_on

NOT_TRUE = (False, None, "", "true", "True", "1", 1, 1.0, "yes", [], {}, "on")
PLAN_NAMES = (  # exactly as PACK-BUILD-ADR section 12 names them
    "WT_SEO_SHELL_ENABLED", "WT_TYPE_SCALE_ENABLED", "WT_SHARE_ASSETS_ENABLED",
)  # WT_FONT_PRELOAD and WT_BUTTON_CURSOR removed: dead backend mirrors (item 4)


class W1WtFlagTests(SimpleTestCase):
    def test_names_match_the_plan(self):
        self.assertEqual(set(W1_WT_FLAGS), set(PLAN_NAMES))

    def test_every_flag_is_a_real_bool_and_off_by_default(self):
        for name in W1_WT_FLAGS:
            self.assertTrue(hasattr(settings, name), name)
            self.assertIn(getattr(settings, name), (True, False), name)
            self.assertIsNot(getattr(settings, name), True, f"{name} is on by default")

    def test_flag_on_fails_closed_for_anything_but_true(self):
        for name in W1_WT_FLAGS:
            for value in NOT_TRUE:
                with override_settings(**{name: value}):
                    self.assertIs(flag_on(name), False, f"{name}={value!r}")
            with override_settings(**{name: True}):
                self.assertIs(flag_on(name), True, name)

    def test_no_clash_with_other_waves(self):
        self.assertFalse(set(W1_WT_FLAGS) & (set(W1_FLAGS) | set(W2_FLAGS)))

    def test_modules_exist_off_and_unwired(self):
        for name in W1_WT_FLAGS:
            key = name.lower()
            self.assertIn(key, DEFAULTS, key)
            self.assertIs(DEFAULTS[key], False, key)
            self.assertNotIn(key, WIRED, key)
        keys = [key for key, _group, _default in MODULES]
        self.assertEqual(len(keys), len(set(keys)))

    def test_feature_rows_exist_and_do_not_warn(self):
        rows = {f.flag: f for f in FEATURES if f.flag}
        for name in W1_WT_FLAGS:
            self.assertIn(name, rows, name)
            self.assertFalse(rows[name].optional, name)
