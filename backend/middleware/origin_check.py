"""
Origin check for cookie-authenticated writes (T-33).

SameSite=Lax cookies are sent on same-site requests, and a sibling
subdomain of usamif.com is same-site. So a page on another subdomain can
send a cross-origin POST that carries the auth cookie. This middleware
refuses such writes (mode "enforce") or only logs them (mode "log").

Settings: ORIGIN_CHECK_MODE = "log" (default) | "enforce" | "off".
Allowed origins come from CSRF_TRUSTED_ORIGINS (exact match; wildcard
entries are not supported, shortcut: add exact origins when needed).
"""

import logging
from urllib.parse import urlsplit

from django.conf import settings
from django.http import JsonResponse

logger = logging.getLogger("security.origin_check")

UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
# Exempt: the payment provider calls this server-to-server; it is signed (T-30).
# The CSP report endpoint takes browser reports that may carry no Origin; it stores no user data (P09-S2-T18).
EXEMPT_PREFIXES = ("/api/v1/payments/webhook/", "/api/v1/ops/csp-report/")
MODES = ("log", "enforce", "off")


def parse_mode(value):
    value = (value or "").strip().lower()
    return value if value in MODES else "log"


def _origin_of(url):
    parts = urlsplit(url or "")
    if not parts.scheme or not parts.netloc:
        return None
    return f"{parts.scheme}://{parts.netloc}".lower()


def _trusted_origins():
    origins = getattr(settings, "CSRF_TRUSTED_ORIGINS", None) or []
    return {o.strip().rstrip("/").lower() for o in origins if o.strip()}


def _safe_path(path, limit=200):
    """Path for a log line: no query string, no control characters, capped."""
    path = (path or "").split("?", 1)[0]
    path = "".join(ch if ch.isprintable() else "?" for ch in path)
    return path[:limit]


class OriginCheckMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def _has_auth_cookie(self, request):
        rest_auth = getattr(settings, "REST_AUTH", None) or {}
        names = (
            rest_auth.get("JWT_AUTH_COOKIE"),
            rest_auth.get("JWT_AUTH_REFRESH_COOKIE"),  # refresh runs after the access cookie expired
            getattr(settings, "SESSION_COOKIE_NAME", "sessionid"),
        )
        return any(n and n in request.COOKIES for n in names)

    def _is_allowed(self, request):
        """Return (allowed, origin_host_for_log)."""
        trusted = _trusted_origins()
        origin = request.META.get("HTTP_ORIGIN")
        if origin:
            return origin.strip().lower() in trusted, urlsplit(origin).netloc or "invalid"
        referer = request.META.get("HTTP_REFERER")
        if referer:
            ref_origin = _origin_of(referer)
            return ref_origin in trusted, urlsplit(referer).netloc or "invalid"
        site = request.META.get("HTTP_SEC_FETCH_SITE", "").strip().lower()
        return site in ("same-origin", "none"), "absent"

    def __call__(self, request):
        mode = parse_mode(getattr(settings, "ORIGIN_CHECK_MODE", "log"))
        if (
            mode != "off"
            and request.method in UNSAFE_METHODS
            and not request.path.startswith(EXEMPT_PREFIXES)
            and self._has_auth_cookie(request)
        ):
            allowed, host = self._is_allowed(request)
            if not allowed:
                logger.warning(
                    "cross-site write %s %s origin_host=%s mode=%s",
                    request.method,
                    _safe_path(request.path),
                    _safe_path(host, 100),
                    mode,
                )
                if mode == "enforce":
                    return JsonResponse({"code": "cross_site_refused"}, status=403)
        return self.get_response(request)
