"""P18 task 10 (ADR-P18-002): list the models one provider credential can use.

- Read-only: nothing is written to the DB. Only successful lists are cached, for 5 minutes.
- Never raises to the caller and never blocks a learner call (nothing at runtime calls this).
- Messages carry no exception text and no secret values.
- Providers without a list API (azure_openai) report status "unsupported", not an error.
- The provider adapters are the only code here that touches the network (_FETCHERS).
"""

import ipaddress
import json
import logging
import os
import re
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import List
from urllib.parse import urlparse

from django.core.cache import cache

from services import ai_providers

logger = logging.getLogger(__name__)

CACHE_SECONDS = 300
TIMEOUT_SECONDS = 10
MAX_BODY_BYTES = 2_000_000
MAX_MODELS = 2000

STATUS_OK = "ok"
STATUS_ERROR = "error"  # the provider call failed
STATUS_NO_KEY = "no_key"  # no usable credential
STATUS_UNSUPPORTED = "unsupported"  # the provider has no list API
STATUS_EMPTY = "empty"  # the provider answered with no models: treated as unknown


@dataclass
class Result:
    status: str
    models: List[str] = field(default_factory=list)
    message: str = ""
    cached: bool = False

    @property
    def ok(self):
        return self.status == STATUS_OK


# ---------------------------------------------------------------- provider adapters


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _https_get_json(url, headers):
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers={"Accept": "application/json", **headers}, method="GET")
    with opener.open(req, timeout=TIMEOUT_SECONDS) as resp:
        body = resp.read(MAX_BODY_BYTES + 1)
    if len(body) > MAX_BODY_BYTES:
        raise ValueError("response too large")
    return json.loads(body)


def _host_is_public(host):
    """Resolve at call time (ADR-P18-005) and refuse any non-public address.

    shortcut: resolve-then-connect leaves a DNS rebinding window; pin the IP in a custom
    connection class if this ever fronts untrusted tenants.
    """
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError:
        return False
    if not infos:
        return False
    for info in infos:
        try:
            if ai_providers._ip_blocked(ipaddress.ip_address(info[4][0])):
                return False
        except ValueError:
            return False
    return True


def _ids(items, key):
    out = []
    for item in items or []:
        value = item.get(key) if isinstance(item, dict) else None
        if isinstance(value, str) and value:
            out.append(value)
    return out


def _fetch_bedrock(secret, region):
    import boto3
    from botocore.config import Config

    kwargs = {"region_name": region or os.environ.get("AWS_BEDROCK_REGION", "us-east-2")}
    if secret:
        kwargs["aws_access_key_id"] = secret["access_key_id"]
        kwargs["aws_secret_access_key"] = secret["secret_access_key"]
    client = boto3.client(
        "bedrock",
        config=Config(connect_timeout=5, read_timeout=TIMEOUT_SECONDS, retries={"max_attempts": 1}),
        **kwargs,
    )
    return _ids(client.list_foundation_models().get("modelSummaries"), "modelId")


def _fetch_openai(secret, region):
    data = _https_get_json("https://api.openai.com/v1/models", {"Authorization": f"Bearer {secret['api_key']}"})
    return _ids(data.get("data"), "id")


def _fetch_anthropic(secret, region):
    data = _https_get_json(
        "https://api.anthropic.com/v1/models?limit=1000",
        {"x-api-key": secret["api_key"], "anthropic-version": "2023-06-01"},
    )
    return _ids(data.get("data"), "id")


def _fetch_gemini(secret, region):
    data = _https_get_json(
        "https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000",
        {"x-goog-api-key": secret["api_key"]},
    )
    return [n[len("models/"):] if n.startswith("models/") else n for n in _ids(data.get("models"), "name")]


def _fetch_openai_compatible(secret, region):
    base = secret["base_url"].rstrip("/")
    host = (urlparse(base).hostname or "").lower()
    if not _host_is_public(host):
        raise ValueError("host is not allowed")
    data = _https_get_json(base + "/models", {"Authorization": f"Bearer {secret['api_key']}"})
    return _ids(data.get("data"), "id")


_FETCHERS = {
    "bedrock": _fetch_bedrock,
    "openai": _fetch_openai,
    "anthropic": _fetch_anthropic,
    "google_gemini": _fetch_gemini,
    "openai_compatible": _fetch_openai_compatible,
}


# ---------------------------------------------------------------- core


def _cache_key(provider, source, cred_id, version, region):
    raw = f"p18disc:{provider}:{source}:{cred_id}:{version}:{region or ''}"
    return re.sub(r"[^A-Za-z0-9:_.-]", "_", raw)[:200]


def _run(provider, secret, region, key, refresh):
    """Fetch (or serve from cache). `secret` is the decoded secret dict, or None for the AWS default chain."""
    if not ai_providers.is_known(provider):
        return Result(STATUS_UNSUPPORTED, message="unknown provider")
    fetch = _FETCHERS.get(provider)
    if fetch is None:
        return Result(STATUS_UNSUPPORTED, message="this provider has no model list API")
    if not refresh:
        hit = cache.get(key)
        if hit is not None:
            return Result(STATUS_OK, list(hit), cached=True)
    try:
        models = sorted(set(fetch(secret, region)))[:MAX_MODELS]
    except Exception as exc:  # class name only: the text may carry URLs or key fragments
        logger.warning("AI model discovery failed (%s): %s", provider, type(exc).__name__)
        return Result(STATUS_ERROR, message=f"provider call failed ({type(exc).__name__})")
    if not models:
        return Result(STATUS_EMPTY, message="the provider returned no models")
    cache.set(key, models, CACHE_SECONDS)
    return Result(STATUS_OK, models)


def discover_credential(cred, refresh=False):
    """Discover with one stored credential (AIProviderCredential)."""
    if not cred.is_active:
        return Result(STATUS_NO_KEY, message="credential is inactive")
    if cred.provider not in _FETCHERS:
        return _run(cred.provider, None, cred.region, "", refresh)
    try:
        secret = json.loads(cred.get_secret())
        if ai_providers.validate_secret(cred.provider, secret):
            raise ValueError("secret does not fit provider")
    except Exception:
        return Result(STATUS_NO_KEY, message="credential cannot be read")
    key = _cache_key(cred.provider, "vault", cred.pk, cred.version, cred.region)
    return _run(cred.provider, secret, cred.region, key, refresh)


def discover_for_provider(provider, refresh=False):
    """Discover with whatever credential the runtime would use for this provider."""
    if provider not in _FETCHERS:
        return _run(provider, None, "", "", refresh)
    from services import ai_credentials

    try:
        resolved = ai_credentials.resolve(provider)
        if resolved.source == "none":
            return Result(STATUS_NO_KEY, message="no usable credential for this provider")
        if provider == "bedrock":
            keys = resolved.keys()
            secret = {"access_key_id": keys[0], "secret_access_key": keys[1]} if keys else None
        else:
            secret = ai_credentials.secret_for(resolved)
            if secret is None:
                return Result(STATUS_NO_KEY, message="no usable credential for this provider")
    except Exception:
        return Result(STATUS_NO_KEY, message="credential cannot be read")
    key = _cache_key(provider, resolved.source, resolved.credential_id, resolved.version, resolved.region)
    return _run(provider, secret, resolved.region, key, refresh)


_REGION_PREFIX = re.compile(r"^(us|eu|apac|global|us-gov)\.")


def _variants(model_id, provider):
    out = {model_id, model_id.split(":")[0]}
    if provider == "bedrock":
        out |= {_REGION_PREFIX.sub("", v) for v in list(out)}
    return out


def check_route_models(provider, model_ids):
    """Return (verdict, unlisted, message). verdict: "ok", "refuse" or "warn".

    "warn" means discovery could not give a list (failed, no key, no list API, empty), so the
    save is allowed. "refuse" means discovery worked and some id is not in the list.
    """
    result = discover_for_provider(provider)
    if not result.ok:
        return "warn", [], f"models could not be checked: {result.message}"
    listed = set()
    for m in result.models:
        listed |= _variants(m, provider)
    unlisted = [m for m in model_ids if not (_variants(m, provider) & listed)]
    if unlisted:
        return "refuse", unlisted, "model id is not in the provider's model list"
    return "ok", [], ""
