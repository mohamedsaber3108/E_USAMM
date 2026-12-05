"""Request id: accept a safe incoming X-Request-ID or make a UUID4.

The id is stored on the request, exposed to log records through a
contextvar + logging filter, and returned in the response header.
"""

import contextvars
import logging
import re
import uuid

REQUEST_ID_HEADER = "X-Request-ID"
# fullmatch (not $) so a trailing newline is rejected.
_SAFE_ID = re.compile(r"[A-Za-z0-9-]{8,64}")

_request_id_var = contextvars.ContextVar("request_id", default="-")


def get_request_id():
    return _request_id_var.get()


class RequestIDFilter(logging.Filter):
    """Adds record.request_id ("-" when there is no request)."""

    def filter(self, record):
        record.request_id = _request_id_var.get()
        return True


class RequestIDMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = request.META.get("HTTP_X_REQUEST_ID", "")
        if isinstance(incoming, str) and _SAFE_ID.fullmatch(incoming):
            request_id = incoming
        else:
            request_id = str(uuid.uuid4())
        request.request_id = request_id
        # Lets request_logging.py (reads HTTP_X_REQUEST_ID) show the same id.
        request.META["HTTP_X_REQUEST_ID"] = request_id
        token = _request_id_var.set(request_id)
        try:
            response = self.get_response(request)
        finally:
            _request_id_var.reset(token)
        response[REQUEST_ID_HEADER] = request_id
        return response
