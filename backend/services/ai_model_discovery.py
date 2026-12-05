"""P18 task 10 (ADR-P18-002): list the models one provider credential can use.

- Read-only: nothing is written to the DB. Only successful lists are cached, for 5 minutes.
- Never raises to the caller and never blocks a learner call (nothing at runtime calls this).
- Messages carry no exception text and no secret values.
- Providers without a list API (azure_openai) report status "unsupported", not an error.
- The provider adapters are the only code here that touches the network (_FETCHERS).
"""

import http.client
import ipaddress
import json
import logging
import os
import re
import socket
import ssl
import time
from dataclasses import dataclass, field
from typing import List
from urllib.parse import urlparse

from django.conf import settings
from django.core.cache import cache

from services import ai_providers

logger = logging.getLogger(__name__)

CACHE_SECONDS = 300
TIMEOUT_SECONDS = 10  # default for settings.AI_DISCOVERY_DEADLINE_SECONDS: whole request, not per read
MAX_BODY_BYTES = 2_000_000
READ_CHUNK = 65536
MAX_MODELS = 2000
MODEL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,199}$")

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


def _deadline_seconds():
    try:
        value = float(getattr(settings, "AI_DISCOVERY_DEADLINE_SECONDS", TIMEOUT_SECONDS))
    except (TypeError, ValueError):
        return TIMEOUT_SECONDS
    return value if value > 0 else TIMEOUT_SECONDS


def _remaining(deadline):
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError("deadline passed")
    return left


def resolve_public_ip(host):
    """Resolve once at call time (ADR-P18-005). Every answer must be public, else refuse.

    Returns the first address. The caller connects to that exact address, so a second
    DNS answer (rebinding) can never be used.
    """
    infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addrs = []
    for info in infos:
        addr = info[4][0]
        if ai_providers.ip_blocked(ipaddress.ip_address(addr)):  # ValueError on junk: refused too
            raise ValueError("host is not allowed")
        addrs.append(addr)
    if not addrs:
        raise ValueError("host did not resolve")
    return addrs[0]


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """Dials a checked IP, but sends SNI and the Host header for the name and verifies the cert for the name."""

    def __init__(self, host, ip, deadline):
        super().__init__(host, 443, timeout=_remaining(deadline))
        self._pinned_ip = ip
        self._deadline = deadline
        self._tls_context = ssl.create_default_context()  # CERT_REQUIRED and check_hostname on

    def connect(self):
        raw = socket.create_connection((self._pinned_ip, 443), timeout=_remaining(self._deadline))
        try:
            self.sock = self._tls_context.wrap_socket(raw, server_hostname=self.host)
        except Exception:
            raw.close()
            raise


def _https_get_json(url, headers):
    """GET one https URL. One DNS answer, pinned. No redirects. Total deadline. Body capped."""
    deadline = time.monotonic() + _deadline_seconds()
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https" or not host or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError("url is not allowed")
    ip = resolve_public_ip(host)
    path = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
    conn = _PinnedHTTPSConnection(host, ip, deadline)
    try:
        conn.request("GET", path, headers={"Accept": "application/json", **headers})
        resp = conn.getresponse()
        if resp.status != 200:  # a 3xx is an error too: redirects are never followed
            raise ValueError(f"unexpected status class {resp.status // 100}xx")
        chunks, total = [], 0
        while True:
            if conn.sock is not None:
                conn.sock.settimeout(_remaining(deadline))
            chunk = resp.read1(READ_CHUNK)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_BODY_BYTES:
                raise ValueError("response too large")
            chunks.append(chunk)
            _remaining(deadline)
    finally:
        conn.close()
    return json.loads(b"".join(chunks))


def _ids(items, key):
    out = []
    for item in items or []:
        value = item.get(key) if isinstance(item, dict) else None
        if isinstance(value, str) and value:
            out.append(value)
    return out


def clean_names(names):
    """Keep only well-formed model names. Others (long, markup, empty) are dropped."""
    return [n for n in names if isinstance(n, str) and MODEL_NAME_RE.fullmatch(n)]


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
    if ai_providers.validate_secret("openai_compatible", secret):  # full PR 135 URL rules, every call
        raise ValueError("secret does not fit provider")
    base = secret["base_url"].rstrip("/")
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


def _vault_on():
    return bool(getattr(settings, "AI_VAULT_ENABLED", False))


def _run(provider, secret, region, key, refresh):
    """Fetch (or serve from cache). `secret` is the decoded secret dict, or None for the AWS default chain."""
    if not ai_providers.is_known(provider):
        return Result(STATUS_UNSUPPORTED, message="unknown provider")
    fetch = _FETCHERS.get(provider)
    if fetch is None:
        return Result(STATUS_UNSUPPORTED, message="this provider has no model list API")
    if not _vault_on():
        return Result(STATUS_NO_KEY, message="the credential vault is off")
    if not refresh:
        hit = cache.get(key)
        if hit is not None:
            return Result(STATUS_OK, list(hit), cached=True)
    try:
        models = sorted(set(clean_names(fetch(secret, region))))[:MAX_MODELS]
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
    if not _vault_on():  # before resolve(): that may probe the AWS default chain (a network call)
        return Result(STATUS_NO_KEY, message="the credential vault is off")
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
            if secret is None or ai_providers.validate_secret(provider, secret):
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
