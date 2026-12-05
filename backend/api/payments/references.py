"""Order reference v2: E-YYYY-XXXXXXXX (ADR-P07-002). Generated server side only."""
import re
import secrets

from django.utils import timezone

# Crockford base32: no I, L, O, U.
ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
BODY_LEN = 8
MAX_TRIES = 5
V2_RE = re.compile(r"^[A-Z0-9]{1,4}-\d{4}-[0-9A-HJKMNP-TV-Z]{8}$")


def new_order_reference(platform_code: str = "E", exists=None) -> str:
    """Return a fresh reference. `exists(ref)` reports a clash; retry up to 5 times."""
    year = timezone.now().year
    for _ in range(MAX_TRIES):
        body = "".join(secrets.choice(ALPHABET) for _ in range(BODY_LEN))
        ref = f"{platform_code}-{year}-{body}"
        if exists is None or not exists(ref):
            return ref
    raise RuntimeError("could not generate a unique order reference")
