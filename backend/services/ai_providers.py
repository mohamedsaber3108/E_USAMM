"""P18 (ADR-P18-005): registry of AI providers and the secret JSON each one stores in the vault.

Every key is optional at the system level: a provider only works once a Super Admin adds a
credential for it. This module only validates; it never calls a provider and never logs values.
"""

import json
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
        return [f"unknown provider: {str(provider)[:40]}"]
    if isinstance(data, (str, bytes)):
        try:
            data = json.loads(data)
        except ValueError:
            return ["secret is not valid JSON"]
    if not isinstance(data, dict):
        return ["secret must be a JSON object"]
    spec = PROVIDERS[provider]
    allowed = set(spec["required"]) | set(spec["optional"])
    errors = [f"unknown key: {str(k)[:40]}" for k in data if k not in allowed]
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
            parsed = urlparse(value)
            if parsed.scheme != "https" or not parsed.hostname:
                errors.append(f"{key} must be an https URL")
            elif parsed.username or parsed.password:
                errors.append(f"{key} must not contain credentials")
    return errors
