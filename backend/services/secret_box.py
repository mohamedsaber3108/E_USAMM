"""Encrypt and decrypt vault secrets (P18, ADR-P18-001).

Keys come from env AI_CREDENTIALS_MASTER_KEY: comma-separated Fernet keys,
newest first. The first key encrypts; all keys decrypt. Fails closed: there
is no fallback to SECRET_KEY. Plaintext and keys are never logged.
"""
import hashlib
import hmac
import os

from cryptography.fernet import Fernet, InvalidToken, MultiFernet

ENV_NAME = "AI_CREDENTIALS_MASTER_KEY"


class SecretBoxUnavailable(Exception):
    """Master key is missing or invalid, or a token cannot be decrypted."""


def _box() -> MultiFernet:
    raw = os.environ.get(ENV_NAME, "")
    keys = [k.strip() for k in raw.split(",") if k.strip()]
    if not keys:
        raise SecretBoxUnavailable(f"{ENV_NAME} is not set")
    try:
        return MultiFernet([Fernet(k.encode()) for k in keys])
    except (ValueError, TypeError):
        raise SecretBoxUnavailable(f"{ENV_NAME} holds an invalid key") from None


def encrypt(plaintext: str) -> str:
    return _box().encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt(token: str) -> str:
    try:
        return _box().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeError):
        raise SecretBoxUnavailable("token cannot be decrypted with the configured keys") from None


def fingerprint(plaintext: str) -> str:
    """Short non-reversible id for UI masking: last 4 chars + keyed HMAC prefix.

    Keyed with the current (first) master key, so a leaked fingerprint cannot be
    guessed offline. shortcut: it changes when the first key rotates.
    """
    keys = [k.strip() for k in os.environ.get(ENV_NAME, "").split(",") if k.strip()]
    if not keys:
        raise SecretBoxUnavailable(f"{ENV_NAME} is not set")
    digest = hmac.new(keys[0].encode(), plaintext.encode("utf-8"), hashlib.sha256).hexdigest()[:8]
    # shortcut: last 4 chars are shown; secrets under 12 chars show none of them.
    tail = plaintext[-4:] if len(plaintext) >= 12 else ""
    return f"...{tail}#{digest}"
