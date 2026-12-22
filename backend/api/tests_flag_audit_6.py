"""Flag audit batch 6: flags 51-60 of the *_ENABLED settings in config/settings/base.py, sorted A-Z.

51 PAYMENT_FUNNEL_ENABLED    OFF/ON: api/payments/test_funnel.py (True at 40, False at 103)
52 PEOPLE_IMPORT_ENABLED     OFF/ON: api/people/tests.py (True at 272, False at 311: staff gets 404)
53 PRACTICE_V2_ENABLED       OFF/ON: api/practice/tests_views_v2.py (True at 81) and tests_admin_api.py,
                             tests_daily_drill.py, tests_visual_api.py (False)
54 PROGRAMS_BUILDER_ENABLED  DEAD: only base.py, feature_registry.py and the name list in services/pack_flags.py
                             mention it. No view or task reads it. The live builder gate is the
                             singular PROGRAM_BUILDER_ENABLED (flag 55).
55 PROGRAM_BUILDER_ENABLED   OFF/ON: api/programs/tests_builder.py (ON dict at 19, False at 59)
56 PROMO_BATCH_TOOLS_ENABLED OFF/ON: api/payments/test_promo_batch.py (True at 42, False at 161)
57 QUALITY_GATE3_ENABLED     OFF/ON: services/tests/test_p16_s2_batch1.py (False at 98, True at 103+)
58 RECEIPTS_ENABLED          OFF/ON: api/payments/test_receipts.py (True at 43, False at 119)
59 RECEIPT_PDF_ENABLED       DEAD: only base.py mentions it. Nothing reads it.
60 REVIEW_QUEUE_ENABLED      OFF/ON: api/learning/tests_review.py (True at 128, False at 202: 404)

Eight flags already have OFF and ON tests, so none are repeated here. Two are DEAD.
This file adds: every flag is a bool in settings, production code reads the eight live flags,
and an expectedFailure detector for each dead flag.
Finding: the plural PROGRAMS_BUILDER_ENABLED and the singular PROGRAM_BUILDER_ENABLED are two different flags.
Only the singular one gates the builder API.
"""
import unittest
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

BACKEND = Path(__file__).resolve().parent.parent

# live flag -> one production file that reads it (not a test, not base.py)
READERS = {
    "PAYMENT_FUNNEL_ENABLED": "api/payments/funnel.py",
    "PEOPLE_IMPORT_ENABLED": "api/people/views.py",
    "PRACTICE_V2_ENABLED": "api/practice/flags.py",
    "PROGRAM_BUILDER_ENABLED": "api/programs/flags.py",
    "PROMO_BATCH_TOOLS_ENABLED": "api/payments/promo_batch.py",
    "QUALITY_GATE3_ENABLED": "services/quality_bar.py",
    "RECEIPTS_ENABLED": "api/payments/receipts.py",
    "REVIEW_QUEUE_ENABLED": "api/learning/views_review.py",
}
DEAD = ("PROGRAMS_BUILDER_ENABLED", "RECEIPT_PDF_ENABLED")

# files that only list or declare a flag, so they do not count as a reader
NOT_READERS = {"base.py", "feature_registry.py", "pack_flags.py"}


def production_readers(name):
    found = []
    for path in BACKEND.rglob("*.py"):
        if path.name in NOT_READERS or "tests" in path.name or path.name.startswith("test_"):
            continue
        if "tests" in path.parts or "migrations" in path.parts:
            continue
        if name in path.read_text(encoding="utf-8", errors="ignore"):
            found.append(str(path.relative_to(BACKEND)))
    return found


class FlagAudit6Tests(SimpleTestCase):
    def test_every_flag_is_a_bool_in_settings(self):
        for name in list(READERS) + list(DEAD):
            self.assertTrue(hasattr(settings, name), name)
            self.assertIsInstance(getattr(settings, name), bool, name)

    def test_production_code_reads_every_live_flag(self):
        for name, rel in READERS.items():
            text = (BACKEND / rel).read_text(encoding="utf-8")
            self.assertIn(name, text, f"{rel} does not read {name}")

    @unittest.expectedFailure
    def test_dead_programs_builder_flag_has_a_reader(self):
        self.assertTrue(production_readers("PROGRAMS_BUILDER_ENABLED"))

    @unittest.expectedFailure
    def test_dead_receipt_pdf_flag_has_a_reader(self):
        self.assertTrue(production_readers("RECEIPT_PDF_ENABLED"))
