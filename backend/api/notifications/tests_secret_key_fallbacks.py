"""SECRET_KEY rotation: old keys in SECRET_KEY_FALLBACKS must still verify unsubscribe links."""

import runpy
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase, override_settings

from api.notifications import unsubscribe

OLD_KEY = "fake-old-key-for-tests-only"
NEW_KEY = "fake-new-key-for-tests-only"
BASE_PY = Path(__file__).resolve().parents[2] / "config" / "settings" / "base.py"


def _load_base(**env):
    with mock.patch.dict("os.environ", {"SECRET_KEY": NEW_KEY, **env}):
        return runpy.run_path(str(BASE_PY))


class SecretKeyFallbacksTests(SimpleTestCase):
    def test_token_signed_with_old_key_still_reads(self):
        with override_settings(SECRET_KEY=OLD_KEY, SECRET_KEY_FALLBACKS=[]):
            token = unsubscribe.make_token(7, "promotion")
        with override_settings(SECRET_KEY=NEW_KEY, SECRET_KEY_FALLBACKS=[]):
            self.assertIsNone(unsubscribe.read_token(token))
        with override_settings(SECRET_KEY=NEW_KEY, SECRET_KEY_FALLBACKS=[OLD_KEY]):
            self.assertEqual(unsubscribe.read_token(token), (7, "promotion"))

    def test_env_parsing(self):
        self.assertEqual(_load_base(SECRET_KEY_FALLBACKS="")["SECRET_KEY_FALLBACKS"], [])
        self.assertEqual(
            _load_base(SECRET_KEY_FALLBACKS=" a, ,b,")["SECRET_KEY_FALLBACKS"], ["a", "b"]
        )
        with mock.patch.dict("os.environ", {}, clear=False):
            import os

            os.environ.pop("SECRET_KEY_FALLBACKS", None)
            self.assertEqual(_load_base()["SECRET_KEY_FALLBACKS"], [])
