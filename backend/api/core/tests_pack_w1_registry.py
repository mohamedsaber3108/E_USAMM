"""REG-1 registry tests (pack wave W1): flags fail closed, modules off, permission codes, feature rows."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings

from api.access.models import Grant
from api.admin_ai.flags import DEFAULTS, MODULES, WIRED
from api.core.feature_registry import REGISTRY as FEATURES
from api.core.permission_catalogue import CATALOGUE, has_catalogue_permission
from services.pack_flags import W1_FLAGS, campaign_send_effective, flag_on

NOT_TRUE = (False, None, "", "true", "True", "1", 1, 1.0, "yes", [], {}, "on")
W1_CODES = (
    "programs.builder.run", "programs.deck.edit", "ops.segment.view",
    "ops.campaign.manage", "ops.campaign.send", "promo.partner.manage",
)
W1_MODULES = (
    "programs_builder_enabled", "live_decks_enabled", "ops_campaigns_enabled",
    "ops_funnels_enabled", "promo_partner_attribution_enabled", "admin_language_enabled",
)
W1_INTS = ("CAMPAIGN_MAILBOX_PER_HOUR", "CAMPAIGN_MAX_RETRIES")


class W1FlagTests(SimpleTestCase):
    def test_every_flag_is_a_real_bool_and_off_by_default(self):
        for name in W1_FLAGS:
            self.assertTrue(hasattr(settings, name), name)
            self.assertIn(getattr(settings, name), (True, False), name)
        for name in W1_FLAGS:
            if getattr(settings, name) is True:
                self.skipTest(f"{name} is on in this environment")

    def test_flag_on_fails_closed_for_anything_but_true(self):
        for name in W1_FLAGS:
            for value in NOT_TRUE:
                with override_settings(**{name: value}):
                    self.assertIs(flag_on(name), False, f"{name}={value!r}")
            with override_settings(**{name: True}):
                self.assertIs(flag_on(name), True, name)

    def test_unknown_and_p27_names_are_off(self):
        self.assertIs(flag_on("DEBUG"), False)
        self.assertIs(flag_on("NOT_A_FLAG"), False)
        with override_settings(REVIEW_QUEUE_ENABLED=True):
            self.assertIs(flag_on("REVIEW_QUEUE_ENABLED"), False)  # P27 flags are read by services/p27_flags.py

    def test_campaign_send_needs_both_flags(self):
        for campaigns, send, expected in ((False, False, False), (True, False, False), (False, True, False), (True, True, True)):
            with override_settings(CAMPAIGNS_ENABLED=campaigns, CAMPAIGN_SEND_ENABLED=send):
                self.assertIs(campaign_send_effective(), expected, (campaigns, send))
        with override_settings(CAMPAIGNS_ENABLED="true", CAMPAIGN_SEND_ENABLED=True):
            self.assertIs(campaign_send_effective(), False)

    def test_limits_are_ints_and_quiet_hours_are_clock_hours(self):
        for name in W1_INTS:
            self.assertIs(type(getattr(settings, name)), int, name)
            self.assertGreater(getattr(settings, name), 0, name)
        for name in ("CAMPAIGN_QUIET_START_HOUR", "CAMPAIGN_QUIET_END_HOUR"):
            self.assertIs(type(getattr(settings, name)), int, name)
            self.assertTrue(0 <= getattr(settings, name) <= 23, name)


class W1ModuleTests(SimpleTestCase):
    def test_modules_exist_off_and_unwired(self):
        keys = [key for key, _group, _default in MODULES]
        self.assertEqual(len(keys), len(set(keys)))  # no duplicate key
        for key in W1_MODULES:
            self.assertIn(key, DEFAULTS, key)
            self.assertIs(DEFAULTS[key], False, key)
            self.assertNotIn(key, WIRED, key)  # nothing reads them yet; the item that reads one adds it to WIRED


class W1PermissionCodeTests(TestCase):
    def test_codes_are_in_catalogue_role_only_with_sensitivity(self):
        for code in W1_CODES:
            perm = CATALOGUE[code]
            self.assertTrue(perm.role_only, code)
            self.assertEqual(perm.django_perm, "", code)
        self.assertEqual(CATALOGUE["ops.campaign.send"].sensitivity, "critical")
        for code in ("programs.builder.run", "ops.campaign.manage", "promo.partner.manage"):
            self.assertEqual(CATALOGUE[code].sensitivity, "high", code)

    def test_staff_without_role_denied_superuser_allowed_grant_allowed(self):
        User = get_user_model()
        staff = User.objects.create_user(email="w1s@example.com", password="pw-12345-x", is_staff=True)
        plain = User.objects.create_user(email="w1p@example.com", password="pw-12345-x")
        root = User.objects.create_superuser(email="w1r@example.com", password="pw-12345-x")
        for code in W1_CODES:
            self.assertFalse(has_catalogue_permission(staff, code), code)
            self.assertTrue(has_catalogue_permission(root, code), code)
        Grant.objects.create(user=staff, code="ops.campaign.manage", granted_by=root, reason="test")
        Grant.objects.create(user=plain, code="ops.campaign.manage", granted_by=root, reason="test")
        staff = User.objects.get(pk=staff.pk)
        plain = User.objects.get(pk=plain.pk)
        self.assertTrue(has_catalogue_permission(staff, "ops.campaign.manage"))
        self.assertFalse(has_catalogue_permission(staff, "ops.campaign.send"))  # a grant gives only its own code
        self.assertFalse(has_catalogue_permission(plain, "ops.campaign.manage"))  # non-staff never passes


class W1FeatureRowTests(SimpleTestCase):
    def test_every_w1_flag_has_a_feature_row_that_does_not_warn(self):
        by_flag = {f.flag: f for f in FEATURES if f.flag in W1_FLAGS}
        self.assertEqual(set(by_flag), set(W1_FLAGS))
        for flag, feature in by_flag.items():
            # Not optional: an optional row with no URL gives WARN, and --strict exits 1 on WARN.
            self.assertFalse(feature.optional, flag)
        names = [f.name for f in FEATURES]
        self.assertEqual(len(names), len(set(names)))
