"""P18 task 8: one place that decides which AI credentials to use.

Order: active vault credential (only if settings.AI_VAULT_ENABLED), then explicit
AWS env keys, then the boto3 default chain, else none.

Vault secret format: JSON {"access_key_id": "...", "secret_access_key": "..."}.
The resolved object carries no secret. Call keys() to read them when building a client.
"""

import json
import logging
import os
from dataclasses import dataclass
from typing import Optional

from django.conf import settings

logger = logging.getLogger(__name__)

DEFAULT_REGION = "us-east-2"


@dataclass(frozen=True)
class Resolved:
    source: str  # "vault" | "env" | "default_chain" | "none"
    region: str
    credential_id: Optional[int] = None
    version: Optional[int] = None

    @property
    def cache_key(self):
        return (self.source, self.credential_id, self.version, self.region)

    def __repr__(self):
        return (
            f"<Resolved source={self.source} id={self.credential_id} "
            f"version={self.version} region={self.region}>"
        )

    def keys(self):
        """Return (access_key_id, secret_access_key), or None for the default chain."""
        if self.source == "env":
            return os.environ.get("AWS_ACCESS_KEY_ID", ""), os.environ.get("AWS_SECRET_ACCESS_KEY", "")
        if self.source == "vault":
            from api.admin_ai.models import AIProviderCredential

            cred = AIProviderCredential.objects.get(pk=self.credential_id)
            data = json.loads(cred.get_secret())
            return data["access_key_id"], data["secret_access_key"]
        return None


_warned = set()  # (reason, credential id, version) already logged; one warning per distinct key


def _warn_once(reason, cred_id, version):
    key = (reason, cred_id, version)
    if key in _warned:
        return
    _warned.add(key)
    logger.warning("AI vault: %s (id=%s, version=%s); %s", reason, cred_id, version, _fallback_text())


def _fallback_text():
    if getattr(settings, "AI_VAULT_STRICT", False):
        return "strict mode: no fallback"
    return "falling back to env/default chain"


def _vault_pick(provider, region):
    """Return (id, version, region) of the active vault credential that decrypts, else None."""
    from django.db.models import F

    from api.admin_ai.models import AIProviderCredential
    from services import ai_providers
    from services.secret_box import SecretBoxUnavailable

    cred = (
        AIProviderCredential.objects.filter(provider=provider, is_active=True)
        .exclude(encrypted_secret="")
        # T09: the primary first, then the most recently rotated. A never-rotated row (null) sorts last
        # on every database (Postgres would put nulls first on a plain descending sort).
        .order_by("-is_primary", F("rotated_at").desc(nulls_last=True), "-pk")
        .first()
    )
    if cred is None:
        _warn_once("no active vault credential (revoked, inactive or missing)", None, None)
        return None
    try:  # prove it decrypts now; the plain value is dropped at once
        data = json.loads(cred.get_secret())
        if provider == "bedrock":
            if not (data["access_key_id"] and data["secret_access_key"]):
                raise ValueError("empty key")
        elif ai_providers.validate_secret(provider, data):
            raise ValueError("secret does not fit provider")
    except SecretBoxUnavailable:
        _warn_once("master key unavailable", cred.pk, cred.version)
        return None
    except Exception:  # bad token, bad JSON, missing field: never log the cause text
        _warn_once("credential could not be decrypted", cred.pk, cred.version)
        return None
    return cred.pk, cred.version, region or cred.region or None


def resolve_other(provider, region=None) -> Resolved:
    """Non-Bedrock providers (ADR-P18-005): vault only. No env or default-chain fallback."""
    region = region or ""
    if getattr(settings, "AI_VAULT_ENABLED", False):
        try:
            picked = _vault_pick(provider, region)
        except Exception:
            _warn_once("lookup failed", None, None)
            picked = None
        if picked:
            cid, version, vregion = picked
            return Resolved("vault", vregion or "", cid, version)
    return Resolved("none", region)


def secret_for(resolved):
    """Return the secret dict of a vault-resolved credential (any provider), else None."""
    if resolved.source != "vault":
        return None
    from api.admin_ai.models import AIProviderCredential

    try:
        cred = AIProviderCredential.objects.get(pk=resolved.credential_id)
    except AIProviderCredential.DoesNotExist:
        return None
    if not cred.is_active or cred.version != resolved.version:
        return None
    return json.loads(cred.get_secret())


def resolve(provider="bedrock", region=None) -> Resolved:
    if provider != "bedrock":
        return resolve_other(provider, region)
    explicit = region
    region = region or os.environ.get("AWS_BEDROCK_REGION", DEFAULT_REGION)
    if getattr(settings, "AI_VAULT_ENABLED", False):
        try:
            picked = _vault_pick(provider, explicit)
        except Exception:  # DB down or table missing: do not break AI
            _warn_once("lookup failed", None, None)
            picked = None
        if picked:
            cid, version, vregion = picked
            return Resolved("vault", vregion or region, cid, version)  # shortcut: DB read per call, add a short TTL if it shows up in profiles
        if getattr(settings, "AI_VAULT_STRICT", False):
            return Resolved("none", region)
    if os.environ.get("AWS_ACCESS_KEY_ID") and os.environ.get("AWS_SECRET_ACCESS_KEY"):
        return Resolved("env", region)
    try:
        import boto3

        if boto3.Session().get_credentials() is not None:
            return Resolved("default_chain", region)
    except Exception:
        pass
    return Resolved("none", region)
