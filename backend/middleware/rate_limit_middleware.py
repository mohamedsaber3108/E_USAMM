"""
Rate Limit Middleware for E-USAM Platform
Handles rate limit exceeded responses with user-friendly messages
and provides decorators for protecting sensitive endpoints.
"""

import logging
import threading
import time
from functools import wraps
from typing import Callable, Optional, Dict, Any
from django.http import JsonResponse
from django.core.cache import cache
from django.conf import settings
from django.utils.translation import gettext_lazy as _


def ratelimit_error(request, exception=None):
    """
    Custom rate limit error handler.
    Returns a user-friendly JSON response when rate limit is exceeded.
    """
    return JsonResponse(
        {
            "error": "Rate limit exceeded",
            "detail": str(
                _("You have made too many requests. Please try again later.")
            ),
            "retry_after": 3600,  # seconds
        },
        status=429,
    )


logger = logging.getLogger(__name__)

try:
    from redis.exceptions import RedisError
except ImportError:  # redis client not installed (e.g. locmem cache only)

    class RedisError(Exception):
        pass


# ADR-P09-005 (revised): only cache connection errors are caught. Any other
# exception (a bad key, a bad rate string) is a bug and must propagate.
CACHE_ERRORS = (RedisError, ConnectionError, TimeoutError)

# When the cache is down: auth routes and AI routes use a per-process local
# counter (weaker by the worker count, far better than no limit); staff/MFA
# verify fail closed (503); every other route fails open.
FALLBACK_AUTH_LIMIT = 5
FALLBACK_AUTH_WINDOW = 15 * 60
CLOSED_RETRY_AFTER = 60

# Logged at most once per minute per level. No client data goes in the log.
_WARN_EVERY_SECONDS = 60
_last_warning = [float("-inf")]  # WARNING timer (non-auth routes)
_last_error = [float("-inf")]  # ERROR timer (auth routes)
_cache_down = [False]


def report_cache_down(exc: Exception, auth: bool = False) -> None:
    """Log that the cache is down: ERROR for auth routes, WARNING elsewhere, once a minute each."""
    _cache_down[0] = True
    timer, level = (_last_error, logging.ERROR) if auth else (_last_warning, logging.WARNING)
    now = time.monotonic()
    if now - timer[0] >= _WARN_EVERY_SECONDS:
        timer[0] = now
        logger.log(
            level,
            "rate limit cache unavailable (%s); local fallback or fail-open in use",
            type(exc).__name__,
        )


def note_cache_ok() -> None:
    """Log one INFO line when the cache works again after an outage."""
    if _cache_down[0]:
        _cache_down[0] = False
        logger.info("rate limit cache recovered; shared limits are on again")


class LocalCounter:
    """Per-process counters with a time window (shortcut: not shared between workers)."""

    def __init__(self):
        self._data = {}
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window: int) -> tuple[bool, int]:
        """Count one hit. Returns (allowed, seconds until the window ends)."""
        now = time.monotonic()
        with self._lock:
            if len(self._data) > 10000:
                self._data = {k: v for k, v in self._data.items() if v[1] > now}
            count, expires = self._data.get(key, (0, 0.0))
            if expires <= now:
                count, expires = 0, now + window
            count += 1
            self._data[key] = (count, expires)
            return count <= limit, int(expires - now) + 1

    def clear(self) -> None:
        with self._lock:
            self._data.clear()


local_counter = LocalCounter()


class RateLimitExceeded(Exception):
    """Custom exception for rate limit exceeded"""

    pass


class RateLimiter:
    """
    A flexible rate limiter that uses Django's cache backend.
    Supports both IP-based and user-based rate limiting.
    """

    def __init__(
        self,
        key_prefix: str,
        max_requests: int,
        window_seconds: int = 3600,
        block_duration: int = 3600,
        fallback: Optional[tuple] = None,
        auth: bool = False,
    ):
        """
        Initialize the rate limiter.

        Args:
            key_prefix: Unique prefix for cache keys
            max_requests: Maximum requests allowed in the window
            window_seconds: Time window in seconds (default: 1 hour)
            block_duration: How long to block after exceeding (default: 1 hour)
        """
        self.key_prefix = key_prefix
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.block_duration = block_duration
        # (limit, window) used per process when the cache is down; None = fail open.
        self.fallback = fallback
        self.auth = auth

    def local_check(self, identifier: str) -> tuple[bool, int]:
        """Local per-process check, used when the shared cache is down."""
        limit, window = self.fallback
        allowed, _ = local_counter.hit(f"{self.key_prefix}:{identifier}", limit, window)
        return allowed, 0

    def _get_cache_key(self, identifier: str) -> str:
        """Generate cache key for the identifier"""
        return f"ratelimit:{self.key_prefix}:{identifier}"

    def _get_block_key(self, identifier: str) -> str:
        """Generate block key for the identifier"""
        return f"ratelimit:blocked:{self.key_prefix}:{identifier}"

    def is_blocked(self, identifier: str) -> bool:
        """Check if identifier is currently blocked"""
        block_key = self._get_block_key(identifier)
        return cache.get(block_key) is not None

    def get_remaining_requests(self, identifier: str) -> int:
        """Get remaining requests for identifier"""
        cache_key = self._get_cache_key(identifier)
        current_count = cache.get(cache_key, 0)
        return max(0, self.max_requests - current_count)

    def check_rate_limit(self, identifier: str) -> tuple[bool, int]:
        """
        Check and increment rate limit for identifier.

        Returns:
            tuple: (is_allowed, remaining_requests)
        """
        try:
            result = self._check_rate_limit(identifier)
        except CACHE_ERRORS as exc:  # cache down: local fallback or fail open, never 500
            report_cache_down(exc, auth=self.auth)
            if self.fallback:
                return self.local_check(identifier)
            return True, self.max_requests
        note_cache_ok()
        return result

    def _check_rate_limit(self, identifier: str) -> tuple[bool, int]:
        # Check if blocked
        if self.is_blocked(identifier):
            return False, 0

        cache_key = self._get_cache_key(identifier)
        current_count = cache.get(cache_key, 0)

        if current_count >= self.max_requests:
            # Block the identifier
            block_key = self._get_block_key(identifier)
            cache.set(block_key, True, self.block_duration)
            return False, 0

        # Increment counter
        if current_count == 0:
            cache.set(cache_key, 1, self.window_seconds)
        else:
            cache.incr(cache_key)

        remaining = self.max_requests - current_count - 1
        return True, remaining

    def reset(self, identifier: str) -> None:
        """Reset rate limit for identifier"""
        cache_key = self._get_cache_key(identifier)
        block_key = self._get_block_key(identifier)
        try:
            cache.delete(cache_key)
            cache.delete(block_key)
        except CACHE_ERRORS as exc:
            report_cache_down(exc, auth=self.auth)


# Pre-configured rate limiters for different endpoint types
RATE_LIMITERS = {
    # Authentication endpoints - strict limits
    # (fallback = per-process limit used while the cache is down)
    "auth_login": RateLimiter(
        "auth_login", max_requests=10, window_seconds=300, block_duration=900,
        fallback=(FALLBACK_AUTH_LIMIT, FALLBACK_AUTH_WINDOW), auth=True,
    ),
    "auth_register": RateLimiter(
        "auth_register", max_requests=5, window_seconds=3600, block_duration=3600,
        fallback=(FALLBACK_AUTH_LIMIT, FALLBACK_AUTH_WINDOW), auth=True,
    ),
    "password_reset": RateLimiter(
        "password_reset", max_requests=3, window_seconds=3600, block_duration=3600,
        fallback=(FALLBACK_AUTH_LIMIT, FALLBACK_AUTH_WINDOW), auth=True,
    ),
    # AI endpoints - moderate limits (expensive operations; same limit locally)
    "ai_coach": RateLimiter(
        "ai_coach", max_requests=50, window_seconds=3600, block_duration=1800,
        fallback=(50, 3600),
    ),
    "ai_tutor": RateLimiter(
        "ai_tutor", max_requests=50, window_seconds=3600, block_duration=1800,
        fallback=(50, 3600),
    ),
    # API general - standard limits
    "api_general": RateLimiter(
        "api_general", max_requests=300, window_seconds=3600, block_duration=600
    ),
    # Notification endpoints
    "notifications": RateLimiter(
        "notifications", max_requests=100, window_seconds=3600, block_duration=600
    ),
    # Gamification endpoints
    "gamification": RateLimiter(
        "gamification", max_requests=200, window_seconds=3600, block_duration=300
    ),
}


def get_client_identifier(request) -> str:
    """
    Get unique identifier for the client.
    Uses user ID if authenticated, otherwise IP address.
    """
    if hasattr(request, "user") and request.user.is_authenticated:
        return f"user:{request.user.id}"

    # Same real-client rule as the view limits. The first part of
    # X-Forwarded-For is client-supplied, so it is not used here.
    from api.core.decorators import client_ip

    return f"ip:{client_ip(request)}"


def rate_limit(limiter_name: str, key_func: Optional[Callable] = None) -> Callable:
    """
    Decorator for rate limiting views.

    Args:
        limiter_name: Name of the pre-configured rate limiter
        key_func: Optional function to generate custom identifier

    Usage:
        @rate_limit('auth_login')
        def login_view(request):
            ...
    """

    def decorator(view_func: Callable) -> Callable:
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            limiter = RATE_LIMITERS.get(limiter_name)
            if not limiter:
                return view_func(request, *args, **kwargs)

            # Get identifier
            if key_func:
                identifier = key_func(request)
            else:
                identifier = get_client_identifier(request)

            # Check rate limit
            is_allowed, remaining = limiter.check_rate_limit(identifier)

            if not is_allowed:
                return JsonResponse(
                    {
                        "error": "Rate limit exceeded",
                        "detail": str(_("Too many requests. Please try again later.")),
                        "retry_after": limiter.block_duration,
                    },
                    status=429,
                    headers={
                        "X-RateLimit-Limit": str(limiter.max_requests),
                        "X-RateLimit-Remaining": "0",
                        "Retry-After": str(limiter.block_duration),
                    },
                )

            # Add rate limit headers to response
            response = view_func(request, *args, **kwargs)

            if hasattr(response, "headers"):
                response.headers["X-RateLimit-Limit"] = str(limiter.max_requests)
                response.headers["X-RateLimit-Remaining"] = str(remaining)

            return response

        return wrapped_view

    return decorator


def rate_limit_viewset_action(limiter_name: str) -> Callable:
    """
    Decorator specifically for ViewSet actions.

    Usage:
        class MyViewSet(viewsets.ModelViewSet):
            @action(detail=False, methods=['post'])
            @rate_limit_viewset_action('auth_login')
            def login(self, request):
                ...
    """
    return rate_limit(limiter_name)


class RateLimitMiddleware:
    """
    Django middleware for global rate limiting.
    Can be configured to apply different limits to different URL patterns.
    """

    # URL patterns and their associated rate limiters
    URL_LIMITS = {
        "/api/v1/auth/login/": "auth_login",
        "/api/v1/auth/register/": "auth_register",
        "/api/v1/auth/password/reset/": "password_reset",
        "/api/v1/auth/password/reset/confirm/": "password_reset",
        "/api/v1/ai/": "ai_coach",
        "/api/v1/notifications/": "notifications",
        "/api/v1/gamification/": "gamification",
    }

    # AI routes with no shared limit today (ai_coach, ai_workspace, admin AI chat).
    # They get the ai_coach limit per process, and only while the cache is down.
    AI_FALLBACK_PREFIXES = ("/api/v1/ai-coach/", "/api/v1/workspace/", "/api/v1/admin/chat/")

    def __init__(self, get_response: Callable):
        self.get_response = get_response

    def _ai_when_cache_down(self, request):
        try:
            cache.get("ratelimit:probe")  # one cheap call to learn if the cache is up
        except CACHE_ERRORS as exc:
            report_cache_down(exc)
            limiter = RATE_LIMITERS["ai_coach"]
            allowed, _left = limiter.local_check(get_client_identifier(request))
            if not allowed:
                return JsonResponse(
                    {
                        "error": "Rate limit exceeded",
                        "detail": str(_("Too many requests. Please try again later.")),
                        "retry_after": limiter.window_seconds,
                    },
                    status=429,
                    headers={"Retry-After": str(limiter.window_seconds)},
                )
        else:
            note_cache_ok()
        return self.get_response(request)

    def __call__(self, request):
        # Skip rate limiting for certain paths
        if self._should_skip(request):
            return self.get_response(request)

        # Find matching rate limiter
        limiter_name = self._get_limiter_for_path(request.path)
        if not limiter_name:
            if request.path.startswith(self.AI_FALLBACK_PREFIXES):
                return self._ai_when_cache_down(request)
            return self.get_response(request)

        limiter = RATE_LIMITERS.get(limiter_name)
        if not limiter:
            return self.get_response(request)

        # Get identifier and check rate limit
        identifier = get_client_identifier(request)
        is_allowed, remaining = limiter.check_rate_limit(identifier)

        if not is_allowed:
            return JsonResponse(
                {
                    "error": "Rate limit exceeded",
                    "detail": str(_("Too many requests. Please try again later.")),
                    "retry_after": limiter.block_duration,
                },
                status=429,
                headers={
                    "X-RateLimit-Limit": str(limiter.max_requests),
                    "X-RateLimit-Remaining": "0",
                    "Retry-After": str(limiter.block_duration),
                },
            )

        # Process request
        response = self.get_response(request)

        # Add rate limit headers
        response["X-RateLimit-Limit"] = str(limiter.max_requests)
        response["X-RateLimit-Remaining"] = str(remaining)

        return response

    def _should_skip(self, request) -> bool:
        """Check if rate limiting should be skipped for this request"""
        # Same rollback flag as the view limits.
        if not getattr(settings, "RATELIMIT_ENABLE", True):
            return True

        # Skip for static files
        if request.path.startswith("/static/") or request.path.startswith("/media/"):
            return True

        # Skip for admin (staff members)
        if (
            request.path.startswith("/django-admin/")
            and hasattr(request, "user")
            and request.user.is_staff
        ):
            return True

        # Skip for health checks
        if request.path in ["/health/", "/healthcheck/", "/api/health/"]:
            return True

        # Skip OPTIONS requests (CORS preflight)
        if request.method == "OPTIONS":
            return True

        return False

    def _get_limiter_for_path(self, path: str) -> Optional[str]:
        """Get the appropriate rate limiter for a path"""
        for url_pattern, limiter_name in self.URL_LIMITS.items():
            if path.startswith(url_pattern):
                return limiter_name
        return None


# Convenience functions for use in views
def check_rate_limit(request, limiter_name: str) -> tuple[bool, int]:
    """
    Check rate limit without decorator.

    Usage:
        is_allowed, remaining = check_rate_limit(request, 'ai_coach')
        if not is_allowed:
            return JsonResponse({'error': 'Rate limited'}, status=429)
    """
    limiter = RATE_LIMITERS.get(limiter_name)
    if not limiter:
        return True, float("inf")

    identifier = get_client_identifier(request)
    return limiter.check_rate_limit(identifier)


def reset_rate_limit(request, limiter_name: str) -> None:
    """
    Reset rate limit for a user/IP.

    Usage:
        reset_rate_limit(request, 'auth_login')
    """
    limiter = RATE_LIMITERS.get(limiter_name)
    if limiter:
        identifier = get_client_identifier(request)
        limiter.reset(identifier)


# DRF throttle classes that integrate with our rate limiter
from rest_framework.throttling import BaseThrottle


class ConfigurableRateThrottle(BaseThrottle):
    """
    DRF throttle class that uses our RateLimiter.

    Usage in settings:
        REST_FRAMEWORK = {
            'DEFAULT_THROTTLE_CLASSES': ['middleware.rate_limit_middleware.ConfigurableRateThrottle'],
            'DEFAULT_THROTTLE_RATES': {
                'auth_login': '10/5min',
                'ai_coach': '50/hour',
            }
        }

    Or per-view:
        class MyView(APIView):
            throttle_classes = [ConfigurableRateThrottle]
            throttle_scope = 'ai_coach'
    """

    scope: Optional[str] = None
    THROTTLE_RATES: Dict[str, str] = {}

    def __init__(self):
        if self.scope:
            self.rate = self.THROTTLE_RATES.get(self.scope, None)
        else:
            self.rate = None

    def allow_request(self, request, view):
        if not self.scope:
            return True

        limiter = RATE_LIMITERS.get(self.scope)
        if not limiter:
            return True

        identifier = get_client_identifier(request)
        is_allowed, _ = limiter.check_rate_limit(identifier)
        return is_allowed

    def wait(self):
        """Return the recommended wait time in seconds"""
        if self.scope:
            limiter = RATE_LIMITERS.get(self.scope)
            if limiter:
                return limiter.block_duration
        return 60


class AnonRateThrottle(ConfigurableRateThrottle):
    """Rate limiting for anonymous users only"""

    def allow_request(self, request, view):
        if hasattr(request, "user") and request.user.is_authenticated:
            return True
        return super().allow_request(request, view)


class UserRateThrottle(ConfigurableRateThrottle):
    """Rate limiting for authenticated users only"""

    def allow_request(self, request, view):
        if not hasattr(request, "user") or not request.user.is_authenticated:
            return True
        return super().allow_request(request, view)
