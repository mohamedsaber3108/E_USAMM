"""P09 A3 (ADR-P09-006): store unhandled server errors, grouped, with no personal data.

Middleware hook: `process_exception` runs only for exceptions no view handled
(those become HTTP 500). Capture must never break the request, so every failure
inside it is swallowed and logged.
"""

import hashlib
import logging
import re
import traceback

from django.core.exceptions import PermissionDenied, SuspiciousOperation
from django.db import transaction
from django.db.models import F
from django.http import Http404
from django.utils import timezone

logger = logging.getLogger(__name__)

_SKIP = (Http404, PermissionDenied, SuspiciousOperation)
_DIGITS = re.compile(r"\d+")


def _route_of(request):
    match = getattr(request, "resolver_match", None)
    route = getattr(match, "route", None) or request.path
    # Query string is never part of request.path. Digits become <n> so ids do not leak or split groups.
    return _DIGITS.sub("<n>", route)[:255]


def _traceback_hash(exc):
    """Hash of file, function and line for each frame. The message and local values are left out."""
    frames = traceback.extract_tb(exc.__traceback__)
    text = "|".join(f"{f.filename}:{f.name}:{f.lineno}" for f in frames)
    return hashlib.sha256(text.encode()).hexdigest()


def record_server_error(request, exc, status_code=500):
    from .models import ServerError

    route = _route_of(request)
    exc_type = type(exc).__name__[:120]
    tb_hash = _traceback_hash(exc)
    fingerprint = hashlib.sha256(f"{exc_type}|{route}|{tb_hash}".encode()).hexdigest()
    now = timezone.now()
    with transaction.atomic():
        updated = ServerError.objects.filter(fingerprint=fingerprint).update(
            count=F("count") + 1, last_seen=now
        )
        if not updated:
            ServerError.objects.create(
                fingerprint=fingerprint,
                route=route,
                method=request.method[:10],
                status_code=status_code,
                exception_type=exc_type,
                traceback_hash=tb_hash,
                last_seen=now,
            )


class ServerErrorCaptureMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if isinstance(exception, _SKIP):
            return None
        try:
            record_server_error(request, exception)
        except Exception:  # capture must never change the response
            logger.warning("server error capture failed", exc_info=False)
        return None
