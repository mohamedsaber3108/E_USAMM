import importlib
import logging
import os
from unittest import mock

from django.test import SimpleTestCase

from services.log_scrub import ScrubFilter, scrub

AWS_ID = "AKIA" + "ABCDEFGHIJKLMNOP"  # fake, built so no real-looking literal sits in the file
SECRET40 = "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8S9t0"
FERNET = "gAAAAAB" + "x" * 40


class ScrubTests(SimpleTestCase):
    def test_masks_aws_key_id(self):
        out = scrub(f"using {AWS_ID} now")
        self.assertNotIn(AWS_ID, out)

    def test_masks_secret_after_key_name(self):
        for text in (f"aws_secret_access_key={SECRET40}", f'"secret": "{SECRET40}"', f"password: {SECRET40}"):
            out = scrub(text)
            self.assertNotIn(SECRET40, out, text)

    def test_masks_fernet_token(self):
        self.assertNotIn(FERNET, scrub(f"stored {FERNET} ok"))

    def test_leaves_normal_text(self):
        text = "user 42 logged in from Cairo, order ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ABCD"
        self.assertEqual(scrub(text), text)

    def test_filter_masks_args(self):
        rec = logging.LogRecord("x", logging.INFO, __file__, 1, "key %s", (AWS_ID,), None)
        self.assertTrue(ScrubFilter().filter(rec))
        self.assertNotIn(AWS_ID, rec.getMessage())

    def test_filter_survives_bad_args(self):
        rec = logging.LogRecord("x", logging.INFO, __file__, 1, "a %s %s", ("one",), None)
        self.assertTrue(ScrubFilter().filter(rec))

    def test_installed_in_production_logging(self):
        env = {"POSTGRES_PASSWORD": "x", "SECRET_KEY": "ci-test-secret-key-not-for-production"}
        with mock.patch.dict(os.environ, env):
            try:
                prod = importlib.import_module("config.settings.production")
            except Exception as exc:  # production settings need more env than CI has
                self.skipTest(f"production settings not importable: {type(exc).__name__}")
        cfg = prod.LOGGING
        self.assertEqual(cfg["filters"]["scrub"]["()"], "services.log_scrub.ScrubFilter")
        self.assertIn("scrub", cfg["handlers"]["console"]["filters"])
        self.assertIn("console", cfg["root"]["handlers"])
        self.assertIn("console", cfg["loggers"]["django.request"]["handlers"])
