"""RG1b: W1 flags that code reads must be defined in settings, default OFF, and turn ON by override."""
from django.conf import settings
from django.test import SimpleTestCase, override_settings

W1_FLAGS = (
    "EMAIL_CAMPAIGNS_ENABLED",
    "CAMPAIGNS_ENABLED",
    "CAMPAIGN_SEND_ENABLED",
    "PARTNER_ATTRIBUTION_ENABLED",
    "OPS_SEGMENTS_ENABLED",
    "OPS_AT_RISK_ENABLED",
    "LEARNER_360_ENABLED",
    "PROGRAM_BUILDER_ENABLED",
    "MASAR_TUTOR_PEDAGOGY_ENABLED",
    "H5P_EMBED_ENABLED",
    "HINT_LADDERS_ENABLED",
    "REVIEW_QUEUE_ENABLED",
    "BKT_SHADOW_ENABLED",
    "BKT_GATING_ENABLED",
)


class W1FlagsDefinedTests(SimpleTestCase):
    def test_each_flag_is_defined_and_off_by_default(self):
        for name in W1_FLAGS:
            with self.subTest(flag=name):
                self.assertTrue(hasattr(settings, name), f"{name} is not defined in settings")
                self.assertIs(getattr(settings, name), False)

    def test_each_flag_turns_on_through_an_override(self):
        for name in W1_FLAGS:
            with self.subTest(flag=name), override_settings(**{name: True}):
                self.assertIs(getattr(settings, name), True)
