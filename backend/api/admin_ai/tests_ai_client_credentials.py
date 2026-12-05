"""P18 s3 task 1: BedrockClient uses explicit keys when set, else the boto3 default chain."""

import os
from unittest import mock

from django.test import SimpleTestCase

from services.ai_service import BedrockClient

KEY_NAMES = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")


def _env(**extra):
    base = {k: v for k, v in os.environ.items() if k not in KEY_NAMES}
    base.update(extra)
    return base


class BedrockClientCredentialTests(SimpleTestCase):
    def _build(self, env):
        with mock.patch.dict("os.environ", env, clear=True), mock.patch("boto3.client") as fake:
            client = BedrockClient().client
        return client, fake

    def test_explicit_keys_are_passed_through(self):
        env = _env(AWS_ACCESS_KEY_ID="test-id", AWS_SECRET_ACCESS_KEY="test-secret")
        client, fake = self._build(env)
        self.assertIs(client, fake.return_value)
        args, kwargs = fake.call_args
        self.assertEqual(args, ("bedrock-runtime",))
        self.assertEqual(kwargs["aws_access_key_id"], "test-id")
        self.assertEqual(kwargs["aws_secret_access_key"], "test-secret")

    def test_empty_keys_use_default_chain(self):
        client, fake = self._build(_env())
        self.assertIs(client, fake.return_value)
        args, kwargs = fake.call_args
        self.assertEqual(args, ("bedrock-runtime",))
        self.assertNotIn("aws_access_key_id", kwargs)
        self.assertNotIn("aws_secret_access_key", kwargs)
        self.assertIn("region_name", kwargs)

    def test_only_one_key_set_uses_default_chain(self):
        _, fake = self._build(_env(AWS_ACCESS_KEY_ID="test-id"))
        self.assertNotIn("aws_access_key_id", fake.call_args.kwargs)
