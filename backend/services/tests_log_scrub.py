import importlib
import logging
import os
import sys
from unittest import mock

from django.test import SimpleTestCase

from services.log_scrub import MASK as MASKED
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

    def test_masks_bearer_and_sk(self):
        sk = "sk-" + "a1B2c3D4e5F6g7H8i9"
        out = scrub(f"Authorization: Bearer abc.def-123_xyz and key {sk}")
        self.assertNotIn("abc.def-123_xyz", out)
        self.assertNotIn(sk, out)

    def test_masks_short_named_values(self):
        for text in ("password=hunter22", "token: abc12345", 'Secret="s3cr3t!"', "passwd=abcdef&x=1"):
            out = scrub(text)
            self.assertIn(MASKED, out, text)
        self.assertNotIn("hunter22", scrub("password=hunter22"))
        self.assertIn("&x=1", scrub("passwd=abcdef&x=1"))
        self.assertEqual(scrub("password=abc"), "password=abc")  # under 6 chars

    def test_filter_scrubs_traceback_and_stack_info(self):
        msg = "bad password=hunter22 sk-" + "a1B2c3D4e5F6g7H8i9"
        try:
            raise ValueError(msg)
        except ValueError:
            rec = logging.LogRecord("x", logging.ERROR, __file__, 1, "failed", None, sys.exc_info())
        rec.stack_info = "stack token=abcdef123"
        ScrubFilter().filter(rec)
        self.assertNotIn("hunter22", rec.exc_text)
        self.assertNotIn("a1B2c3D4e5F6g7H8i9", rec.exc_text)
        self.assertIn("ValueError", rec.exc_text)
        self.assertNotIn("abcdef123", rec.stack_info)

    def test_installed_in_production_logging(self):
        env = {"POSTGRES_PASSWORD": "x", "SECRET_KEY": "ci-test-secret-key-not-for-production"}
        with mock.patch.dict(os.environ, env):
            prod = importlib.import_module("config.settings.production")  # must import: fail, not skip
        cfg = prod.LOGGING
        self.assertEqual(cfg["filters"]["scrub"]["()"], "services.log_scrub.ScrubFilter")
        self.assertIn("scrub", cfg["handlers"]["console"]["filters"])
        self.assertIn("console", cfg["root"]["handlers"])
        self.assertIn("console", cfg["loggers"]["django.request"]["handlers"])
