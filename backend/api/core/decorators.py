"""
Rate limiting decorators for API views
"""

import hashlib
import ipaddress
import logging
from functools import wraps

from rest_framework import status
from rest_framework.response import Response

from middleware.rate_limit_middleware import (
    CACHE_ERRORS,
    CLOSED_RETRY_AFTER,
    FALLBACK_AUTH_LIMIT,
    FALLBACK_AUTH_WINDOW,
    local_counter,
    note_cache_ok,
    report_cache_down,
)

logger = logging.getLogger(__name__)


def ratelimit(key="user", rate="10/h", method="POST"):
    """
    Rate limiting decorator for API views.

    Args:
        key: The key to use for rate limiting ('user', 'ip', or a custom key)
        rate: The rate limit string (e.g., '10/h' for 10 requests per hour)
        method: The HTTP method to apply rate limiting to

    Usage:
        @ratelimit(key='ip', rate='5/m', method='POST')
        def login(request):
            ...
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            # Check if request method matches
            if request.method != method:
                return view_func(request, *args, **kwargs)

            # Try to use django-ratelimit if available
            try:
                from django_ratelimit.core import is_ratelimited
                from django_ratelimit.decorators import ratelimit as django_ratelimit

                # Apply the rate limit
                @django_ratelimit(key=key, rate=rate, method=method)
                def rate_limited_view(req, *a, **kw):
                    return view_func(req, *a, **kw)

                # Check if rate limited
                if getattr(request, "limited", False):
                    return Response(
                        {"detail": "Rate limit exceeded. Please try again later."},
                        status=status.HTTP_429_TOO_MANY_REQUESTS,
                    )

                return rate_limited_view(request, *args, **kwargs)

            except ImportError:
                # django-ratelimit not installed, skip rate limiting
                return view_func(request, *args, **kwargs)

        return wrapped_view

    return decorator


def _is_trusted_proxy(remote, trusted):
    """remote is one of the trusted entries (single IPs or CIDR ranges such as 172.17.0.0/16)."""
    try:
        addr = ipaddress.ip_address(remote)
    except ValueError:
        return False
    # ::ffff:127.0.0.1 (IPv4 seen through an IPv6 socket) is the same peer as 127.0.0.1.
    if getattr(addr, "ipv4_mapped", None) is not None:
        addr = addr.ipv4_mapped
    for entry in trusted:
        try:
            if addr in ipaddress.ip_network(entry, strict=False):
                return True
        except ValueError:
            continue
    return False


def _plain_ipv4(addr):
    """::ffff:a.b.c.d becomes a.b.c.d; any other value is returned unchanged."""
    try:
        mapped = ipaddress.ip_address(addr).ipv4_mapped if ":" in addr else None
    except ValueError:
        return addr
    return str(mapped) if mapped is not None else addr


def client_ip(request):
    """
    Real client address for rate limits (settings.RATELIMIT_IP_META_KEY).

    X-Real-IP is used only when the connecting peer (REMOTE_ADDR) is in
    settings.TRUSTED_PROXY_IPS (default loopback: nginx in front of gunicorn on
    127.0.0.1:8002; deploy/nginx-eusam.conf sets X-Real-IP to $remote_addr).
    From any other peer the header is ignored and REMOTE_ADDR is the client.
    X-Forwarded-For is never read: its first part is client-supplied.
    """
    # ::ffff:198.51.100.20 and 198.51.100.20 are one peer: key rate limits by the plain IPv4 form.
    remote = _plain_ipv4(request.META.get("REMOTE_ADDR") or "0.0.0.0")
    # EDU-SEC-11: X-Real-IP counts only when the peer is our own proxy (TRUSTED_PROXY_IPS).
    # From any other peer the header is client-written and is ignored.
    from django.conf import settings

    if not _is_trusted_proxy(remote, getattr(settings, "TRUSTED_PROXY_IPS", ["127.0.0.1", "::1"])):
        return remote
    real = request.META.get("HTTP_X_REAL_IP", "").strip()
    if real:
        try:
            ipaddress.ip_address(real)
            return _plain_ipv4(real)
        except ValueError:
            pass
    return remote


def account_key(group, request):
    """
    Rate limit key from the submitted email: a hash, so the email is never
    stored in the cache key or logs. It does not look the account up, so an
    unknown and a known email behave the same.
    """
    try:
        email = str(request.data.get("email", "")).strip().lower()
    except Exception:
        email = ""
    return hashlib.sha256(email.encode("utf-8")).hexdigest()[:32]


def _window_seconds(rate):
    """
    Length of the rate window in seconds, used as Retry-After.
    shortcut: the counter's exact time left is not read from the cache, so this
    is the full window (an upper bound); upgrade if exact waits are needed.
    """
    from django_ratelimit.core import _split_rate

    return int(_split_rate(rate)[1])


def ratelimit_view(key="user", rate="10/h", method="POST", account_rate=None, on_cache_down="open"):
    """
    Rate limiting decorator for class-based views.

    on_cache_down (ADR-P09-005, revised) is what happens when the shared cache
    raises a connection error: "open" lets the request pass, "local" counts it
    in a per-process counter (5 per IP and 5 per account in 15 minutes), and
    "closed" answers 503 with Retry-After (staff login, MFA verify).

    Each decorated view gets its own counter group (class and method name).
    Every call counts. With account_rate, a second counter keyed on the hashed
    submitted email also counts, so many IPs guessing one account are slowed.
    Turn all limits off with settings.RATELIMIT_ENABLE = False.

    Usage:
        class LoginView(APIView):
            @ratelimit_view(key='ip', rate='5/m', method='POST', account_rate='10/15m')
            def post(self, request):
                ...
    """

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(self, request, *args, **kwargs):
            # Check if request method matches
            if request.method != method:
                return view_func(self, request, *args, **kwargs)

            # Try to use django-ratelimit if available
            try:
                from django_ratelimit.core import is_ratelimited

                group = f"{type(self).__name__}.{view_func.__name__}"
                local_wait = 0
                # Count both; do not short-circuit, so each counter stays true.
                try:
                    by_key = is_ratelimited(
                        request, group=group, key=key, rate=rate, method=method, increment=True
                    )
                    by_account = bool(account_rate) and is_ratelimited(
                        request, group=group + ":account", key=account_key,
                        rate=account_rate, method=method, increment=True,
                    )
                    note_cache_ok()
                except CACHE_ERRORS as exc:  # ADR-P09-005 (revised): only cache errors
                    report_cache_down(exc, auth=on_cache_down != "open")
                    if on_cache_down == "closed":
                        return Response(
                            {
                                "detail": "Service temporarily unavailable. Please try again shortly.",
                                "code": "rate_limit_unavailable",
                            },
                            status=status.HTTP_503_SERVICE_UNAVAILABLE,
                            headers={"Retry-After": str(CLOSED_RETRY_AFTER)},
                        )
                    by_key = by_account = False
                    if on_cache_down == "local":
                        if account_rate:
                            # Login-style routes: 5 per IP and 5 per account in 15 minutes.
                            limit, local_wait = FALLBACK_AUTH_LIMIT, FALLBACK_AUTH_WINDOW
                        else:
                            # No account key (register, resend, refresh): the route's own rate, per IP.
                            from django_ratelimit.core import _split_rate

                            limit, local_wait = _split_rate(rate)
                        by_key = not local_counter.hit(
                            f"{group}:ip:{client_ip(request)}", limit, local_wait
                        )[0]
                        if account_rate:
                            by_account = not local_counter.hit(
                                f"{group}:acct:{account_key(group, request)}", limit, local_wait
                            )[0]
                if by_key or by_account:
                    logger.warning(
                        "rate limit 429 route=%s group=%s by=%s",
                        request.path, group, "ip" if by_key else "account",
                    )
                    wait = local_wait or _window_seconds(rate if by_key else account_rate)
                    return Response(
                        {
                            "detail": "Rate limit exceeded. Please try again later.",
                            "code": "rate_limited",
                            "retry_after": wait,
                        },
                        status=status.HTTP_429_TOO_MANY_REQUESTS,
                        headers={"Retry-After": str(wait)},
                    )

                return view_func(self, request, *args, **kwargs)

            except ImportError:
                # django-ratelimit not installed, skip rate limiting
                return view_func(self, request, *args, **kwargs)

        return wrapped_view

    return decorator
