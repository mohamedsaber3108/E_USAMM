"""Cron runs must use production settings; settings package imports the real module."""
import importlib
import os
import sys
from unittest import mock

from django.test import SimpleTestCase

_ENV = {
    "SECRET_KEY": "ci-test-secret-key-not-for-production",
    "POSTGRES_PASSWORD": "dummy-not-real",
}


class CronSettingsTests(SimpleTestCase):
    def test_production_has_crontab_prefix(self):
        with mock.patch.dict(os.environ, _ENV):
            mod = importlib.import_module("config.settings.production")
        self.assertEqual(
            mod.CRONTAB_COMMAND_PREFIX,
            "DJANGO_SETTINGS_MODULE=config.settings.production",
        )

    def test_init_production_branch_imports_real_module(self):
        saved = {k: v for k, v in sys.modules.items() if k == "config.settings"}
        env = dict(_ENV, DJANGO_ENV="production")
        try:
            with mock.patch.dict(os.environ, env):
                sys.modules.pop("config.settings", None)
                pkg = importlib.import_module("config.settings")
            self.assertEqual(
                pkg.CRONTAB_COMMAND_PREFIX,
                "DJANGO_SETTINGS_MODULE=config.settings.production",
            )
            self.assertFalse(pkg.DEBUG)
        finally:
            sys.modules.pop("config.settings", None)
            sys.modules.update(saved)
