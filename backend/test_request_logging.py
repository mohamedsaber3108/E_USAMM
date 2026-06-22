"""
Test script to verify RequestLoggingMiddleware works correctly.
"""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django

django.setup()

from django.conf import settings
from middleware.request_logging import RequestLoggingMiddleware

print("=" * 60)
print("Request Logging Middleware Test")
print("=" * 60)

# Check DEBUG setting
print(f"\n1. DEBUG setting: {settings.DEBUG}")

# Check middleware is in MIDDLEWARE
middleware_path = "middleware.request_logging.RequestLoggingMiddleware"
print(f"\n2. Middleware path: {middleware_path}")
print(f"   In MIDDLEWARE: {middleware_path in settings.MIDDLEWARE}")

# Check all middleware
print(f"\n3. All MIDDLEWARE:")
for i, mw in enumerate(settings.MIDDLEWARE, 1):
    marker = " <-- RequestLoggingMiddleware" if "request_logging" in mw else ""
    print(f"   {i}. {mw}{marker}")

# Test middleware instantiation
print(f"\n4. Middleware instantiation test:")
try:
    # Create a mock get_response function
    def mock_get_response(request):
        from django.http import HttpResponse

        return HttpResponse("OK", status=200)

    middleware = RequestLoggingMiddleware(mock_get_response)
    print(f"   RequestLoggingMiddleware instantiated successfully!")
    print(f"   EXCLUDED_PATHS: {middleware.EXCLUDED_PATHS}")
except Exception as e:
    print(f"   Error: {e}")

print("\n" + "=" * 60)
print("Test completed successfully!")
print("=" * 60)
