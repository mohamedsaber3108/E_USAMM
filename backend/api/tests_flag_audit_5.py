"""Flag audit batch 5: flags 41-50 of the *_ENABLED settings in config/settings/base.py, sorted A-Z.

41 MAILBOX_POOLS_ENABLED        OFF/ON: services/tests/test_mailbox_adapters.py (False at 224, True at 236+)
42 MASAR_TUTOR_PEDAGOGY_ENABLED OFF/ON: api/ai_coach/tests_masar_pedagogy.py (flag-off prompt and call, flag-on script)
43 MASTERY_CHECK_ENABLED        OFF/ON: api/courses/tests_mastery_check.py (False at 202-219, True at 64)
44 OPS_AT_RISK_ENABLED          OFF/ON: api/analytics/tests_at_risk.py (flag off is 404 at 126, RISK_ON at 132)
45 OPS_LIVE_TRACKING_ENABLED    OFF/ON: api/analytics/tests_presence.py (False at 79, True at 29)
46 OPS_SEGMENTS_ENABLED         OFF/ON: api/analytics/tests_segments_api.py (404 while off, 200 with flag on)
47 ORDER_BUNDLE_V2_ENABLED      OFF/ON: api/payments/test_order_bundle_v2.py (True at 20, False at 115)
48 ORDER_EXPIRY_ENABLED         OFF/ON: api/payments/test_order_expiry.py (True at 26, False at 109)
49 PARTNER_ATTRIBUTION_ENABLED  OFF/ON: api/payments/test_promo_attribution.py (404 while off, AdminApiTests with flag on)
50 PAYMENTS_ENABLED             OFF/ON: api/payments/test_payments_guard.py and test_rq107_leftovers.py

All ten already have OFF and ON tests, so none are repeated here. None is dead.
This file adds two cheap checks: every flag is a bool in settings, and production code reads it.
Finding: PARTNER_ATTRIBUTION_ENABLED is assigned twice in base.py (lines 155 and 414). The second wins.
"""
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

BACKEND = Path(__file__).resolve().parent.parent

# flag -> one production file that reads it (not a test, not base.py)
READERS = {
    "MAILBOX_POOLS_ENABLED": "services/mailbox_send.py",
    "MASAR_TUTOR_PEDAGOGY_ENABLED": "api/ai_coach/views.py",
    "MASTERY_CHECK_ENABLED": "services/mastery_check.py",
    "OPS_AT_RISK_ENABLED": "services/at_risk.py",
    "OPS_LIVE_TRACKING_ENABLED": "services/presence.py",
    "OPS_SEGMENTS_ENABLED": "api/analytics/views_insights.py",
    "ORDER_BUNDLE_V2_ENABLED": "api/payments/views.py",
    "ORDER_EXPIRY_ENABLED": "api/payments/jobs.py",
    "PARTNER_ATTRIBUTION_ENABLED": "api/payments/promo_attribution.py",
    "PAYMENTS_ENABLED": "api/payments/views.py",
}


class FlagAudit5Tests(SimpleTestCase):
    def test_every_flag_is_a_bool_in_settings(self):
        for name in READERS:
            self.assertTrue(hasattr(settings, name), name)
            self.assertIsInstance(getattr(settings, name), bool, name)

    def test_production_code_reads_every_flag(self):
        for name, rel in READERS.items():
            text = (BACKEND / rel).read_text(encoding="utf-8")
            self.assertIn(name, text, f"{rel} does not read {name}")
