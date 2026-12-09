"""Public endpoint that stores browser CSP violation reports (P09-S2-T18).

Anonymous by design: browsers send reports without credentials. Safe because it
only appends one small row, never echoes input, ignores cookies (no authentication
classes), is throttled per client IP, and has a global hourly ceiling.
Stored: rule name, blocked host, page path. Not stored: IP, user agent, query string, script sample.
"""

import json
from urllib.parse import urlsplit

from django.core.cache import cache
from rest_framework import status as http_status
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import CspReport
from .throttles import CspReportThrottle

MAX_BODY = 8192
HOURLY_CEILING = 600  # shortcut: one cache counter for all callers; move to a metric when ADR-P09-001 lands
CEILING_KEY = "csp_report_hour"


def _clean(value, limit):
    value = value if isinstance(value, str) else ""
    return "".join(ch if ch.isprintable() else "?" for ch in value)[:limit]


def _host_of(value):
    """scheme://host for a URL, a bare keyword (inline, eval, data) otherwise. Never a path or query."""
    value = _clean(value, 2000)
    parts = urlsplit(value)
    if parts.scheme in ("http", "https", "ws", "wss") and parts.netloc:
        return _clean(f"{parts.scheme}://{parts.hostname or ''}", 200)
    return _clean(value.split(":", 1)[0], 40)  # "inline", "eval", "data", "blob"


def _path_of(value):
    return _clean(urlsplit(_clean(value, 2000)).path, 200)


def _extract(payload):
    """One normalised dict from either report format, or None."""
    if isinstance(payload, list):  # Reporting API: list of {"type": "csp-violation", "body": {...}}
        payload = next((x for x in payload if isinstance(x, dict) and x.get("type") == "csp-violation"), None)
        if payload is None:
            return None
        body = payload.get("body")
    elif isinstance(payload, dict):
        body = payload.get("csp-report", payload)
    else:
        return None
    if not isinstance(body, dict):
        return None
    directive = body.get("violated-directive") or body.get("effectiveDirective") or body.get("effective-directive")
    blocked = body.get("blocked-uri") or body.get("blockedURL") or ""
    document = body.get("document-uri") or body.get("documentURL") or ""
    if not isinstance(directive, str) or not directive:
        return None
    return {
        "directive": _clean(directive, 80),
        "blocked": _host_of(blocked),
        "document_path": _path_of(document),
        "disposition": "enforce" if body.get("disposition") == "enforce" else "report",
    }


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([CspReportThrottle])
def csp_report(request):
    try:
        length = int(request.META.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    if length > MAX_BODY:
        return Response(status=http_status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    raw = request._request.body[: MAX_BODY + 1]
    if len(raw) > MAX_BODY:
        return Response(status=http_status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
    try:
        report = _extract(json.loads(raw.decode("utf-8")))
    except (ValueError, UnicodeDecodeError):
        report = None
    if report is None:
        return Response(status=http_status.HTTP_400_BAD_REQUEST)
    cache.add(CEILING_KEY, 0, 3600)
    try:
        seen = cache.incr(CEILING_KEY)
    except ValueError:
        seen = 1
    if seen <= HOURLY_CEILING:
        CspReport.objects.create(**report)
    return Response(status=http_status.HTTP_204_NO_CONTENT)
