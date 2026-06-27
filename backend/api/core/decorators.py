"""
Rate limiting decorators for API views
"""

from functools import wraps
from rest_framework.response import Response
from rest_framework import status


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
                from django_ratelimit.decorators import ratelimit as django_ratelimit
                from django_ratelimit.core import is_ratelimited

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


def ratelimit_view(key="user", rate="10/h", method="POST"):
    """
    Rate limiting decorator for class-based views.

    Usage:
        class LoginView(APIView):
            @ratelimit_view(key='ip', rate='5/m', method='POST')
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

                # Check if rate limited
                if is_ratelimited(request, group='login', key=key, rate=rate, method=method):
                    return Response(
                        {"detail": "Rate limit exceeded. Please try again later."},
                        status=status.HTTP_429_TOO_MANY_REQUESTS,
                    )

                return view_func(self, request, *args, **kwargs)

            except ImportError:
                # django-ratelimit not installed, skip rate limiting
                return view_func(self, request, *args, **kwargs)

        return wrapped_view

    return decorator
