"""
Request Logging Middleware
Logs all API requests for debugging purposes (only in development mode)
"""

import logging
import time
from django.conf import settings

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """
    Middleware to log all API requests for debugging.
    Only active when DEBUG = True (development mode).

    Logs:
    - Request path and method
    - User (if authenticated)
    - Response status code
    - Request duration
    - Errors (if any)
    """

    # Paths to exclude from logging (to reduce noise)
    EXCLUDED_PATHS = [
        "/static/",
        "/media/",
        "/favicon.ico",
        "/health/",
        "/__debug__/",
        "/silk/",  # Django Silk profiling
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Only log in development mode (DEBUG = True)
        if not getattr(settings, "DEBUG", False):
            return self.get_response(request)

        # Skip excluded paths
        if any(request.path.startswith(path) for path in self.EXCLUDED_PATHS):
            return self.get_response(request)

        # Record start time
        start_time = time.time()

        # Get request info
        request_method = request.method
        request_path = request.path
        request_user = self._get_user_info(request)
        request_id = request.META.get("HTTP_X_REQUEST_ID", "-")

        # Log request start
        logger.debug(
            f"[REQUEST START] {request_method} {request_path} "
            f"| User: {request_user} | Request-ID: {request_id}"
        )

        # Store any exception that occurs during request processing
        exception_occurred = None

        try:
            response = self.get_response(request)
        except Exception as e:
            exception_occurred = e
            # Re-raise the exception so Django can handle it
            raise

        finally:
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Get response status
            if exception_occurred:
                status_code = 500
                self._log_error(
                    request_method,
                    request_path,
                    request_user,
                    duration_ms,
                    exception_occurred,
                    request_id,
                )
            else:
                status_code = response.status_code
                self._log_request(
                    request_method,
                    request_path,
                    request_user,
                    status_code,
                    duration_ms,
                    request_id,
                )

        return response

    def _get_user_info(self, request):
        """Get user information from request"""
        if hasattr(request, "user") and request.user.is_authenticated:
            return f"{request.user.email} (ID: {request.user.id})"
        return "Anonymous"

    def _log_request(self, method, path, user, status_code, duration_ms, request_id):
        """Log the request details"""
        # Determine log level based on status code
        if status_code >= 500:
            log_level = logging.ERROR
        elif status_code >= 400:
            log_level = logging.WARNING
        else:
            log_level = logging.INFO

        # Format duration nicely
        if duration_ms < 1000:
            duration_str = f"{duration_ms:.2f}ms"
        else:
            duration_str = f"{duration_ms/1000:.2f}s"

        logger.log(
            log_level,
            f"[REQUEST] {method} {path} | Status: {status_code} | "
            f"User: {user} | Duration: {duration_str} | Request-ID: {request_id}",
        )

    def _log_error(self, method, path, user, duration_ms, exception, request_id):
        """Log request that resulted in an error"""
        duration_str = (
            f"{duration_ms:.2f}ms" if duration_ms < 1000 else f"{duration_ms/1000:.2f}s"
        )

        logger.error(
            f"[REQUEST ERROR] {method} {path} | Status: 500 | "
            f"User: {user} | Duration: {duration_str} | Request-ID: {request_id} | "
            f"Error: {type(exception).__name__}: {str(exception)}"
        )
