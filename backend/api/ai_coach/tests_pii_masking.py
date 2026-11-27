"""T-05b: e-mail and phone are masked in AI prompts and in logs. Bedrock is mocked."""

import os
from unittest import mock

from django.test import SimpleTestCase

from services.ai_service import BedrockClient
from services.pii_masking import mask_pii


class MaskPiiTests(SimpleTestCase):
    def test_email_masked(self):
        self.assertEqual(mask_pii("mail me at ali.k+x@mail.example.com now"), "mail me at [email] now")

    def test_phones_masked(self):
        for number in ("+20 100 123 4567", "01001234567", "0020 100 123 4567", "\u0660\u0661\u0660\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667"):
            self.assertIn("[phone]", mask_pii(f"call {number} please"), number)

    def test_dates_and_small_numbers_kept(self):
        text = "On 2026-11-27 I scored 85 of 100 in 12 lessons"
        self.assertEqual(mask_pii(text), text)

    def test_non_string_passes_through(self):
        self.assertIsNone(mask_pii(None))

    def test_flag_turns_masking_off(self):
        with mock.patch.dict(os.environ, {"AI_MASK_PII": "0"}):
            self.assertEqual(mask_pii("a@b.com"), "a@b.com")

    def test_spaced_local_and_20_prefix_masked(self):
        for number in ("010 0123 4567", "010-0123-4567", "010-1234-5678", "201001234567", "(+20) 100-123-4567"):
            self.assertIn("[phone]", mask_pii(f"call {number} please"), number)

    def test_short_international_like_numbers_kept(self):
        for text in ("score +5 10 20 30 40", "price 1500 EGP", "course 101"):
            self.assertEqual(mask_pii(text), text)

    def test_masking_is_on_by_default(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AI_MASK_PII", None)
            self.assertEqual(mask_pii("a@b.com"), "[email]")


class InvokeModelMaskingTests(SimpleTestCase):
    def setUp(self):
        # The daily cap (T-05c) is tested in admin_ai.tests_ai_budget; here it always allows.
        patcher = mock.patch("services.ai_budget.reserve_call", return_value=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _client(self, **converse_kwargs):
        bc = BedrockClient()
        bc._bedrock_runtime = mock.Mock()
        bc._bedrock_runtime.converse.configure_mock(**converse_kwargs)
        return bc

    def test_prompt_and_system_prompt_masked(self):
        bc = self._client(return_value={"output": {"message": {"content": [{"text": "ok"}]}}})
        out = bc.invoke_model("m", "I am a@b.com, +20 100 123 4567", system_prompt="admin c@d.org")
        self.assertEqual(out, "ok")
        sent = bc._bedrock_runtime.converse.call_args.kwargs
        self.assertEqual(sent["messages"][0]["content"][0]["text"], "I am [email], [phone]")
        system = sent["system"][0]["text"]
        self.assertTrue(system.startswith("admin [email]"))
        self.assertIn("hidden for privacy", system)

    def test_no_note_when_nothing_masked(self):
        bc = self._client(return_value={"output": {"message": {"content": [{"text": "ok"}]}}})
        bc.invoke_model("m", "hello", system_prompt="be kind")
        self.assertEqual(bc._bedrock_runtime.converse.call_args.kwargs["system"][0]["text"], "be kind")

    def test_error_log_has_no_email(self):
        bc = self._client(side_effect=RuntimeError("rejected input from a@b.com"))
        with self.assertLogs("services.ai_service", level="ERROR") as logs:
            self.assertEqual(bc.invoke_model("m", "hi"), "")
        joined = "\n".join(logs.output)
        self.assertNotIn("a@b.com", joined)
        self.assertIn("[email]", joined)
