"""Production LOGGING shape: django.request errors reach a console handler."""
import io
import logging
import logging.config
import os
from unittest import mock

from django.test import SimpleTestCase

_ENV = {
    "SECRET_KEY": "ci-test-secret-key-not-for-production",
    "POSTGRES_PASSWORD": "dummy-not-real",
}


def _load_logging():
    import importlib

    with mock.patch.dict(os.environ, _ENV):
        mod = importlib.import_module("config.settings.production")
        return mod.LOGGING


class ProductionLoggingTests(SimpleTestCase):
    def setUp(self):
        self.cfg = _load_logging()

    def test_django_request_error_to_console_once(self):
        lg = self.cfg["loggers"]["django.request"]
        self.assertEqual(lg["level"], "ERROR")
        self.assertEqual(lg["handlers"], ["console"])
        self.assertFalse(lg["propagate"])

    def test_django_server_and_root(self):
        self.assertEqual(self.cfg["loggers"]["django.server"]["level"], "WARNING")
        self.assertEqual(self.cfg["loggers"]["django.server"]["handlers"], ["console"])
        self.assertEqual(self.cfg["root"]["handlers"], ["console"])

    def test_only_stream_handlers_no_files(self):
        for h in self.cfg["handlers"].values():
            self.assertEqual(h["class"], "logging.StreamHandler")
            self.assertNotIn("filename", h)
        self.assertEqual(self.cfg["handlers"]["console"]["filters"], ["scrub", "request_id"])

    def test_record_emitted_with_traceback_and_request_id(self):
        cfg = {**self.cfg, "disable_existing_loggers": False}
        cfg["handlers"] = {
            "console": {**cfg["handlers"]["console"], "stream": io.StringIO()},
        }
        stream = cfg["handlers"]["console"]["stream"]
        saved = logging.getLogger("django.request").handlers[:]
        try:
            logging.config.dictConfig(cfg)
            try:
                raise ValueError("boom")
            except ValueError:
                logging.getLogger("django.request").error("Internal Server Error: /x", exc_info=True)
            out = stream.getvalue()
            self.assertIn("Internal Server Error: /x", out)
            self.assertIn("Traceback", out)
            self.assertIn("ValueError: boom", out)
            self.assertEqual(out.count("Internal Server Error: /x"), 1)
            self.assertIn("[-]", out)
        finally:
            logging.getLogger("django.request").handlers[:] = saved
