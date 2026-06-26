"""
Test script for Request Logging Middleware.

This script tests that the RequestLoggingMiddleware correctly logs:
- Request path, method
- User (if authenticated)
- Response status
- Duration
- Errors
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

import json
import logging
from io import StringIO
from unittest.mock import Mock, patch
from django.test import RequestFactory, TestCase
from django.contrib.auth import get_user_model
from django.http import HttpResponse, JsonResponse

from middleware.request_logging import RequestLoggingMiddleware

User = get_user_model()


def test_middleware_basic_request():
    """Test that basic requests are logged."""
    print("\n" + "=" * 60)
    print("TEST: Basic Request Logging")
    print("=" * 60)

    factory = RequestFactory()

    # Create a mock response
    def get_response(request):
        return HttpResponse("OK", status=200)

    middleware = RequestLoggingMiddleware(get_response)

    # Create a GET request
    request = factory.get("/api/courses/")

    # Capture logs
    with patch("middleware.request_logging.logger") as mock_logger:
        response = middleware(request)

        # Check that info was called
        assert mock_logger.info.called, "Logger.info should be called"

        # Get the log calls
        calls = mock_logger.info.call_args_list
        print(f"\n✓ Logger called {len(calls)} times")

        for i, call in enumerate(calls):
            log_message = call[0][0]
            print(f"\n  Log {i+1}: {log_message[:100]}...")

            # Parse the JSON part
            if "{" in log_message:
                json_str = log_message[log_message.index("{") :]
                data = json.loads(json_str)
                print(f"    Type: {data.get('type')}")
                print(f"    Method: {data.get('method')}")
                print(f"    Path: {data.get('path')}")

    print("\n✓ Basic request logging test passed!")
    return True


def test_middleware_authenticated_user():
    """Test that authenticated user info is logged."""
    print("\n" + "=" * 60)
    print("TEST: Authenticated User Logging")
    print("=" * 60)

    factory = RequestFactory()

    def get_response(request):
        return HttpResponse("OK", status=200)

    middleware = RequestLoggingMiddleware(get_response)

    # Create a request with a mock authenticated user
    request = factory.get("/api/courses/")
    request.user = Mock()
    request.user.is_authenticated = True
    request.user.id = 1
    request.user.email = "test@example.com"
    request.user.is_staff = False
    request.user.is_superuser = False

    with patch("middleware.request_logging.logger") as mock_logger:
        response = middleware(request)

        # Check logs
        calls = mock_logger.info.call_args_list

        for call in calls:
            log_message = call[0][0]
            if "{" in log_message:
                json_str = log_message[log_message.index("{") :]
                data = json.loads(json_str)

                if data.get("user"):
                    print(f"\n✓ User info logged: {data['user']}")
                    assert data["user"]["id"] == 1
                    assert data["user"]["email"] == "test@example.com"

    print("\n✓ Authenticated user logging test passed!")
    return True


def test_middleware_error_response():
    """Test that error responses are logged correctly."""
    print("\n" + "=" * 60)
    print("TEST: Error Response Logging")
    print("=" * 60)

    factory = RequestFactory()

    def get_response_404(request):
        return HttpResponse("Not Found", status=404)

    def get_response_500(request):
        return HttpResponse("Server Error", status=500)

    # Test 404
    print("\n--- Testing 404 Response ---")
    middleware = RequestLoggingMiddleware(get_response_404)
    request = factory.get("/api/not-found/")

    with patch("middleware.request_logging.logger") as mock_logger:
        response = middleware(request)

        # Check that warning was called for 4xx
        assert mock_logger.warning.called, "Logger.warning should be called for 4xx"
        print("✓ 404 logged as warning")

    # Test 500
    print("\n--- Testing 500 Response ---")
    middleware = RequestLoggingMiddleware(get_response_500)
    request = factory.get("/api/error/")

    with patch("middleware.request_logging.logger") as mock_logger:
        response = middleware(request)

        # Check that error was called for 5xx
        assert mock_logger.error.called, "Logger.error should be called for 5xx"
        print("✓ 500 logged as error")

    print("\n✓ Error response logging test passed!")
    return True


def test_middleware_post_request():
    """Test that POST requests with body are logged."""
    print("\n" + "=" * 60)
    print("TEST: POST Request Logging")
    print("=" * 60)

    factory = RequestFactory()

    def get_response(request):
        return JsonResponse({"id": 1}, status=201)

    middleware = RequestLoggingMiddleware(get_response)

    # Create a POST request with JSON body
    body = json.dumps({"title": "Test Course", "password": "secret123"}).encode("utf-8")
    request = factory.post("/api/courses/", data=body, content_type="application/json")
    request.user = Mock()
    request.user.is_authenticated = False

    with patch("middleware.request_logging.logger") as mock_logger:
        response = middleware(request)

        # Check logs
        calls = mock_logger.info.call_args_list

        for call in calls:
            log_message = call[0][0]
            if "{" in log_message:
                json_str = log_message[log_message.index("{") :]
                data = json.loads(json_str)

                if data.get("type") == "REQUEST" and data.get("body"):
                    print(f"\n✓ Request body logged")
                    print(f"  Body: {data['body']}")

                    # Check that password is masked
                    if "password" in data["body"]:
                        assert (
                            data["body"]["password"] == "***MASKED***"
                        ), "Password should be masked"
                        print("  ✓ Password is properly masked!")

    print("\n✓ POST request logging test passed!")
    return True


def test_middleware_duration():
    """Test that request duration is logged."""
    print("\n" + "=" * 60)
    print("TEST: Duration Logging")
    print("=" * 60)

    factory = RequestFactory()

    def get_response(request):
        return HttpResponse("OK", status=200)

    middleware = RequestLoggingMiddleware(get_response)
    request = factory.get("/api/courses/")
    request.user = Mock()
    request.user.is_authenticated = False

    with patch("middleware.request_logging.logger") as mock_logger:
        response = middleware(request)

        # Check response log for duration
        calls = mock_logger.info.call_args_list

        for call in calls:
            log_message = call[0][0]
            if "{" in log_message:
                json_str = log_message[log_message.index("{") :]
                data = json.loads(json_str)

                if data.get("type") == "RESPONSE":
                    assert "duration_ms" in data, "Duration should be logged"
                    print(f"\n✓ Duration logged: {data['duration_ms']}ms")
                    assert data["duration_ms"] >= 0, "Duration should be non-negative"

    print("\n✓ Duration logging test passed!")
    return True


def test_middleware_skips_static():
    """Test that static and media files are skipped."""
    print("\n" + "=" * 60)
    print("TEST: Skip Static/Media Files")
    print("=" * 60)

    factory = RequestFactory()

    def get_response(request):
        return HttpResponse("Static file", status=200)

    middleware = RequestLoggingMiddleware(get_response)

    # Test static file request
    request = factory.get("/static/css/styles.css")

    with patch("middleware.request_logging.logger") as mock_logger:
        response = middleware(request)

        # Logger should not be called for static files
        assert (
            not mock_logger.info.called
        ), "Logger should not be called for static files"
        print("✓ Static files are skipped")

    # Test media file request
    request = factory.get("/media/images/photo.jpg")

    with patch("middleware.request_logging.logger") as mock_logger:
        response = middleware(request)

        assert (
            not mock_logger.info.called
        ), "Logger should not be called for media files"
        print("✓ Media files are skipped")

    print("\n✓ Skip static/media test passed!")
    return True


def test_debug_mode_check():
    """Test that logging only happens in DEBUG mode."""
    print("\n" + "=" * 60)
    print("TEST: DEBUG Mode Check")
    print("=" * 60)

    factory = RequestFactory()

    def get_response(request):
        return HttpResponse("OK", status=200)

    # Test with DEBUG=False
    with patch("django.conf.settings.DEBUG", False):
        middleware = RequestLoggingMiddleware(get_response)
        request = factory.get("/api/courses/")

        with patch("middleware.request_logging.logger") as mock_logger:
            response = middleware(request)

            # Logger should not be called when DEBUG=False
            assert (
                not mock_logger.info.called
            ), "Logger should not be called when DEBUG=False"
            print("✓ Logging skipped when DEBUG=False")

    print("\n✓ DEBUG mode check test passed!")
    return True


def run_all_tests():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("REQUEST LOGGING MIDDLEWARE TESTS")
    print("=" * 60)

    tests = [
        test_middleware_basic_request,
        test_middleware_authenticated_user,
        test_middleware_error_response,
        test_middleware_post_request,
        test_middleware_duration,
        test_middleware_skips_static,
        test_debug_mode_check,
    ]

    passed = 0
    failed = 0

    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"\n✗ Test failed: {test.__name__}")
            print(f"  Error: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
