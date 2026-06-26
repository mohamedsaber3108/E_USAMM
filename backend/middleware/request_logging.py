"""
Request Logging Middleware for E-USAM backend.

Logs all API requests for debugging purposes in development mode.
"""

import logging
import time
import json
from typing import Callable

from django.conf import settings
from django.http import HttpRequest, HttpResponse

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """
    Middleware to log all API requests for debugging.

    Logs:
    - Request path, method
    - User (if authenticated)
    - Response status
    - Duration
    - Errors

    Only logs in development mode (DEBUG=True).
    """

    def __init__(self, get_response: Callable) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        # Only log if DEBUG is True
        if not settings.DEBUG:
            return self.get_response(request)

        # Skip static files and media requests
        if request.path.startswith("/static/") or request.path.startswith("/media/"):
            return self.get_response(request)

        # Record start time
        start_time = time.time()

        # Log request info
        self._log_request(request)

        # Process request
        response = self.get_response(request)

        # Calculate duration
        duration = time.time() - start_time

        # Log response info
        self._log_response(request, response, duration)

        return response

    def _log_request(self, request: HttpRequest) -> None:
        """Log incoming request details."""
        user_info = self._get_user_info(request)

        log_data = {
            "type": "REQUEST",
            "method": request.method,
            "path": request.path,
            "query_params": dict(request.GET) if request.GET else None,
            "user": user_info,
        }

        # Add request body for POST/PUT/PATCH requests (be careful with sensitive data)
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                content_type = request.content_type
                if content_type and "application/json" in content_type:
                    body = (
                        json.loads(request.body.decode("utf-8"))
                        if request.body
                        else None
                    )
                    # Mask sensitive fields
                    if body and isinstance(body, dict):
                        body = self._mask_sensitive_data(body)
                    log_data["body"] = body
            except Exception:
                log_data["body"] = "[Unable to parse body]"

        logger.info(f"API Request: {json.dumps(log_data, default=str)}")

    def _log_response(
        self, request: HttpRequest, response: HttpResponse, duration: float
    ) -> None:
        """Log outgoing response details."""
        user_info = self._get_user_info(request)

        log_data = {
            "type": "RESPONSE",
            "method": request.method,
            "path": request.path,
            "status": response.status_code,
            "status_text": self._get_status_text(response.status_code),
            "duration_ms": round(duration * 1000, 2),
            "user": user_info,
        }

        # Log errors (4xx and 5xx responses)
        if response.status_code >= 400:
            log_data["error"] = True
            try:
                # Try to get error details from response
                if hasattr(response, "data") and response.data:
                    error_data = response.data
                    if isinstance(error_data, dict):
                        error_data = self._mask_sensitive_data(error_data)
                    log_data["error_details"] = error_data
            except Exception:
                pass

            if response.status_code >= 500:
                logger.error(f"API Error: {json.dumps(log_data, default=str)}")
            else:
                logger.warning(f"API Client Error: {json.dumps(log_data, default=str)}")
        else:
            logger.info(f"API Response: {json.dumps(log_data, default=str)}")

    def _get_user_info(self, request: HttpRequest) -> dict:
        """Extract user information from request."""
        if hasattr(request, "user") and request.user.is_authenticated:
            return {
                "id": request.user.id,
                "email": request.user.email,
                "is_staff": request.user.is_staff,
                "is_superuser": request.user.is_superuser,
            }
        return {"authenticated": False}

    def _get_status_text(self, status_code: int) -> str:
        """Get status text for HTTP status code."""
        status_map = {
            200: "OK",
            201: "Created",
            204: "No Content",
            400: "Bad Request",
            401: "Unauthorized",
            403: "Forbidden",
            404: "Not Found",
            405: "Method Not Allowed",
            500: "Internal Server Error",
            502: "Bad Gateway",
            503: "Service Unavailable",
        }
        return status_map.get(status_code, "Unknown")

    def _mask_sensitive_data(self, data: dict) -> dict:
        """Mask sensitive fields in data."""
        sensitive_fields = [
            "password",
            "password1",
            "password2",
            "token",
            "access_token",
            "refresh_token",
            "secret",
            "api_key",
            "apikey",
            "credit_card",
            "card_number",
            "ssn",
            "social_security",
        ]

        masked = {}
        for key, value in data.items():
            if key.lower() in sensitive_fields:
                masked[key] = "***MASKED***"
            elif isinstance(value, dict):
                masked[key] = self._mask_sensitive_data(value)
            else:
                masked[key] = value

        return masked
