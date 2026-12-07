"""P13B: services.entitlements.enforce, the one check views call."""

from django.contrib.auth import get_user_model
from django.test import TestCase

from api.admin_ai.models import FeatureFlag
from api.billing.errors import EntitlementDenied
from api.billing.models import EntitlementOverride, FeatureDefinition
from services import entitlements as ent

User = get_user_model()


class EnforceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="u@example.com", password="pw12345!")
        self.feat = FeatureDefinition.objects.create(key="ai.hints", name="Hints", value_type="bool", default_value=False)

    def flag_on(self):
        FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": True})

    def test_flag_off_by_default_does_nothing(self):
        self.assertIsNone(ent.enforce(self.user, "ai.hints"))
        self.assertIsNone(ent.enforce(self.user, "nope", units=1, idempotency_key="k1"))

    def test_flag_on_bool_denied_without_grant(self):
        self.flag_on()
        with self.assertRaises(EntitlementDenied) as ctx:
            ent.enforce(self.user, "ai.hints")
        self.assertEqual(ctx.exception.body["code"], "feature_locked")
        self.assertEqual(ctx.exception.body["upsell"], [])

    def test_flag_on_bool_allowed_with_grant(self):
        EntitlementOverride.objects.create(user=self.user, feature=self.feat, value=True)
        self.flag_on()
        self.assertIsNone(ent.enforce(self.user, "ai.hints"))

    def test_flag_on_unknown_key_denied(self):
        self.flag_on()
        with self.assertRaises(EntitlementDenied):
            ent.enforce(self.user, "no.such.key")
