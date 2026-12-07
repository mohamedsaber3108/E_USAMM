"""P18-S2-T07: a canary secret must not appear in logs, repr or the scrubber output."""

import json
import logging
from unittest import mock

from cryptography.fernet import Fernet
from django.test import TestCase, override_settings

from api.admin_ai.models import AIProviderCredential
from services import ai_credentials
from services.log_scrub import MASK, ScrubFilter, scrub

CANARY = "CANARYsecret" + "Z9y8X7w6"  # built here so the literal is not a real key
GOOGLE = "AIza" + "A" * 35


class _Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []
        self.addFilter(ScrubFilter())

    def emit(self, record):
        self.lines.append(self.format(record))


class LeakSweepTests(TestCase):
    def test_scrubber_masks_new_patterns(self):
        for text in (
            f"api_key={CANARY}",
            f'{{"secret_access_key": "{CANARY}"}}',
            f"client_secret: {CANARY}",
            f"key {GOOGLE} used",
        ):
            out = scrub(text)
            self.assertIn(MASK, out, text)
            self.assertNotIn(CANARY, out, text)
            self.assertNotIn(GOOGLE, out, text)

    def test_scrubber_leaves_plain_text(self):
        self.assertEqual(scrub("the api key page loaded"), "the api key page loaded")

    @override_settings(AI_VAULT_ENABLED=True)
    def test_resolver_logs_and_repr_never_hold_canary(self):
        ai_credentials._warned.clear()
        cap = _Capture()
        log = logging.getLogger("services.ai_credentials")
        log.addHandler(cap)
        self.addCleanup(log.removeHandler, cap)
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()}):
            cred = AIProviderCredential(provider="bedrock", label="main", is_active=True)
            cred.set_secret(json.dumps({"access_key_id": CANARY, "secret_access_key": CANARY}))
            cred.save()
            resolved = ai_credentials.resolve()
        # Key now missing: decrypt fails and a warning is logged.
        with mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()}):
            ai_credentials._warned.clear()
            ai_credentials.resolve()
        everything = repr(resolved) + "\n".join(cap.lines) + repr(cred.encrypted_secret[:0]) + cred.fingerprint
        self.assertNotIn(CANARY, everything)
        self.assertTrue(cap.lines)  # the warning really was logged
