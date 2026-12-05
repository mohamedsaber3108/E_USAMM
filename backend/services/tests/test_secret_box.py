import os
from unittest import mock

from cryptography.fernet import Fernet
from django.test import SimpleTestCase

from services import secret_box
from services.secret_box import SecretBoxUnavailable

ENV = secret_box.ENV_NAME


def _env(value):
    return mock.patch.dict(os.environ, {ENV: value})


class SecretBoxTests(SimpleTestCase):
    def test_round_trip(self):
        with _env(Fernet.generate_key().decode()):
            token = secret_box.encrypt("sk-test-12345678901234")
            self.assertNotIn("sk-test", token)
            self.assertEqual(secret_box.decrypt(token), "sk-test-12345678901234")

    def test_rotation(self):
        old = Fernet.generate_key().decode()
        new = Fernet.generate_key().decode()
        with _env(old):
            old_token = secret_box.encrypt("secret")
        with _env(f"{new},{old}"):
            self.assertEqual(secret_box.decrypt(old_token), "secret")
            new_token = secret_box.encrypt("secret")
        with _env(new):
            self.assertEqual(secret_box.decrypt(new_token), "secret")
            with self.assertRaises(SecretBoxUnavailable):
                secret_box.decrypt(old_token)

    def test_missing_key_fails_closed(self):
        for value in ("", " , "):
            with _env(value):
                with self.assertRaises(SecretBoxUnavailable):
                    secret_box.encrypt("x")

    def test_invalid_key_raises(self):
        with _env("not-a-fernet-key"):
            with self.assertRaises(SecretBoxUnavailable):
                secret_box.encrypt("x")

    def test_invalid_token_raises(self):
        with _env(Fernet.generate_key().decode()):
            with self.assertRaises(SecretBoxUnavailable):
                secret_box.decrypt("garbage")

    def test_fingerprint(self):
        secret = "sk-test-abcdefghijkl"
        key1 = Fernet.generate_key().decode()
        key2 = Fernet.generate_key().decode()
        with _env(key1):
            fp = secret_box.fingerprint(secret)
            self.assertEqual(fp, secret_box.fingerprint(secret))
            self.assertNotIn(secret, fp)
            self.assertNotEqual(fp, secret_box.fingerprint(secret + "x"))
            self.assertNotIn("abc", secret_box.fingerprint("abcdef"))
        with _env(key2):
            self.assertNotEqual(fp, secret_box.fingerprint(secret))

    def test_fingerprint_needs_key(self):
        with _env(""):
            with self.assertRaises(SecretBoxUnavailable):
                secret_box.fingerprint("x")
