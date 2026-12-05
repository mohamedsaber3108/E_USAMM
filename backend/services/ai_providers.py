"""P18 (ADR-P18-005): registry of AI providers and the secret JSON each one stores in the vault.

Every key is optional at the system level: a provider only works once a Super Admin adds a
credential for it. This module only validates; it never calls a provider and never logs values.
"""

import ipaddress
import json
import re
import socket
from urllib.parse import urlparse

MAX_VALUE_LEN = 4096
MAX_URL_LEN = 500

# provider -> (required keys, optional keys, url keys that must be https)
PROVIDERS = {
    "bedrock": {"required": ("access_key_id", "secret_access_key"), "optional": (), "urls": ()},
    "openai": {"required": ("api_key",), "optional": (), "urls": ()},
    "anthropic": {"required": ("api_key",), "optional": (), "urls": ()},
    "google_gemini": {"required": ("api_key",), "optional": (), "urls": ()},
    "azure_openai": {"required": ("api_key", "endpoint", "deployment"), "optional": (), "urls": ("endpoint",)},
    "openai_compatible": {"required": ("api_key", "base_url"), "optional": (), "urls": ("base_url",)},
}

PROVIDER_CHOICES = [(name, name) for name in PROVIDERS]


def is_known(provider):
    return provider in PROVIDERS


def validate_secret(provider, data):
    """Return a list of error strings (empty = valid). `data` is a dict or a JSON string.

    Errors name keys and rules only, never values.
    """
    if provider not in PROVIDERS:
        return ["unknown provider"]  # never echo the input: it could be a pasted secret
    if isinstance(data, (str, bytes)):
        try:
            data = json.loads(data)
        except ValueError:
            return ["secret is not valid JSON"]
    if not isinstance(data, dict):
        return ["secret must be a JSON object"]
    spec = PROVIDERS[provider]
    allowed = set(spec["required"]) | set(spec["optional"])
    errors = []
    unknown = [k for k in data if k not in allowed]
    if unknown:  # never echo key names: a pasted secret could be used as a key
        errors.append(f"unknown key (count {len(unknown)})")
    for key in spec["required"]:
        if key not in data:
            errors.append(f"missing key: {key}")
    for key in allowed & set(data):
        value = data[key]
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{key} must be a non-empty string")
            continue
        cap = MAX_URL_LEN if key in spec["urls"] else MAX_VALUE_LEN
        if len(value) > cap:
            errors.append(f"{key} is too long (max {cap})")
        if key in spec["urls"]:
            errors.extend(_check_url(provider, key, value))
    return errors


# Cloud metadata literal IP, built from an int so the dotted form is not written out.
_METADATA_IP = ipaddress.IPv4Address(0xA9FEA9FE)
_BLOCKED_NAMES = {"localhost", "metadata", "metadata.google.internal"}
_BLOCKED_SUFFIXES = (".localhost", ".internal", ".local")
AZURE_SUFFIX = ".openai.azure.com"


# Only digits, dots, hex letters and x, starting with a digit: an IP written in a non-standard way.
_IP_LOOKING = re.compile(r"^[0-9][0-9a-fx.]*$")
_NAT64 = ipaddress.IPv6Network("64:ff9b::/96")


def ip_blocked(ip):
    """True when `ip` (an ipaddress object) is not a public unicast address."""
    if ip.version == 6:
        if ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        elif ip in _NAT64:
            ip = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    return ip == _METADATA_IP or not ip.is_global or ip.is_multicast


_ip_blocked = ip_blocked  # old name, kept for callers of PR 135


def _check_url(provider, key, value):
    """Static URL rules. No DNS lookup here: the adapter must re-resolve at call time (ADR-P18-005)."""
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value):
        return [f"{key} must not contain whitespace or control characters"]
    try:
        parsed = urlparse(value)
        port = parsed.port
        host = (parsed.hostname or "").lower().rstrip(".")
    except ValueError:
        return [f"{key} is not a valid URL"]
    if parsed.scheme != "https" or not host:
        return [f"{key} must be an https URL"]
    if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        return [f"{key} must not contain credentials"]
    if parsed.query or parsed.fragment or "?" in value or "#" in value:
        return [f"{key} must not contain a query or fragment"]
    if port is not None and port != 443:
        return [f"{key} must use port 443"]
    if provider == "azure_openai":
        if not host.endswith(AZURE_SUFFIX) or host.startswith("."):
            return [f"{key} host must end with {AZURE_SUFFIX}"]
        return []
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is None and _IP_LOOKING.match(host):
        # Short, decimal, octal or hex IPv4 forms. inet_aton only classifies; either way we refuse.
        try:
            socket.inet_aton(host)
        except OSError:
            pass
        return [f"{key} host is not allowed"]
    if ip is not None:
        if ip_blocked(ip):
            return [f"{key} host is not allowed"]
    elif host in _BLOCKED_NAMES or host == "localhost" or host.endswith(_BLOCKED_SUFFIXES):
        return [f"{key} host is not allowed"]
    return []
