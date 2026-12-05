"""ADR-P09-005 (revised after PR 139 review): what each route class does when the cache is down.

auth routes: per-process local limit; staff/MFA verify: 503 fail closed;
AI routes: local limit (cost); everything else: fail open.
"""

from unittest import mock

from django.http import JsonResponse
from django.test import RequestFactory, SimpleTestCase
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView

from api.core.decorators import ratelimit_view
from middleware import rate_limit_middleware as rlm


def _down_cache():
    cache = mock.Mock()
    for name in ("get", "set", "incr", "delete"):
        getattr(cache, name).side_effect = ConnectionError("redis down")
    return cache


def _view(mode, account_rate="10/15m"):
    class V(APIView):
        authentication_classes = []
        permission_classes = []

        @ratelimit_view(key="ip", rate="5/m", method="POST", account_rate=account_rate, on_cache_down=mode)
        def post(self, request):
            return Response({"ok": True})

    return V.as_view()


def _post(view, email="a@b.c", ip="203.0.113.7"):
    request = APIRequestFactory().post("/x/", {"email": email}, format="json", REMOTE_ADDR=ip)
    return view(request)


class _Base(SimpleTestCase):
    def setUp(self):
        rlm._last_warning[0] = float("-inf")
        rlm._last_error[0] = float("-inf")
        rlm._cache_down[0] = False
        rlm.local_counter.clear()
        self.factory = RequestFactory()
        self.mw = rlm.RateLimitMiddleware(lambda request: JsonResponse({"ok": True}))


class MiddlewareCacheDownTests(_Base):
    def test_normal_routes_fail_open(self):
        with mock.patch.object(rlm, "cache", _down_cache()):
            for _ in range(60):
                self.assertEqual(self.mw(self.factory.post("/api/v1/courses/")).status_code, 200)

    def test_auth_route_uses_local_fallback_and_blocks_the_6th(self):
        with mock.patch.object(rlm, "cache", _down_cache()):
            codes = [
                self.mw(self.factory.post("/api/v1/auth/login/", REMOTE_ADDR="203.0.113.9")).status_code
                for _ in range(6)
            ]
        self.assertEqual(codes, [200] * 5 + [429])

    def test_auth_fallback_is_per_ip(self):
        with mock.patch.object(rlm, "cache", _down_cache()):
            for _ in range(5):
                self.mw(self.factory.post("/api/v1/auth/login/", REMOTE_ADDR="203.0.113.9"))
            other = self.mw(self.factory.post("/api/v1/auth/login/", REMOTE_ADDR="203.0.113.10"))
        self.assertEqual(other.status_code, 200)

    def test_ai_routes_use_local_fallback_with_ai_limit(self):
        with mock.patch.object(rlm, "cache", _down_cache()):
            for path in ("/api/v1/ai-coach/chat/", "/api/v1/workspace/x/", "/api/v1/admin/chat/"):
                rlm.local_counter.clear()
                codes = [
                    self.mw(self.factory.post(path, REMOTE_ADDR="203.0.113.9")).status_code for _ in range(51)
                ]
                self.assertEqual(codes[:50], [200] * 50, path)
                self.assertEqual(codes[50], 429, path)

    def test_ai_routes_pass_untouched_when_cache_is_up(self):
        cache = mock.Mock()
        with mock.patch.object(rlm, "cache", cache):
            for _ in range(60):
                self.assertEqual(self.mw(self.factory.post("/api/v1/ai-coach/chat/")).status_code, 200)

    def test_non_cache_exception_propagates(self):
        cache = mock.Mock()
        cache.get.side_effect = ValueError("bug")
        with mock.patch.object(rlm, "cache", cache):
            with self.assertRaises(ValueError):
                self.mw(self.factory.post("/api/v1/auth/login/"))
            with self.assertRaises(ValueError):
                self.mw(self.factory.post("/api/v1/ai-coach/chat/"))

    def test_redis_and_timeout_errors_are_caught(self):
        import redis.exceptions as rex

        for exc in (rex.ConnectionError("x"), rex.TimeoutError("x"), TimeoutError("x")):
            cache = mock.Mock()
            cache.get.side_effect = exc
            with mock.patch.object(rlm, "cache", cache):
                self.assertEqual(self.mw(self.factory.post("/api/v1/courses/")).status_code, 200)
                self.assertEqual(self.mw(self.factory.post("/api/v1/auth/login/")).status_code, 200)


class LoggingTests(_Base):
    def test_auth_logs_error_once_a_minute_without_client_data(self):
        request = self.factory.post("/api/v1/auth/login/", REMOTE_ADDR="203.0.113.9")
        with mock.patch.object(rlm, "cache", _down_cache()):
            with self.assertLogs(rlm.logger, level="WARNING") as logs:
                for _ in range(4):
                    self.mw(request)
        self.assertEqual([r.levelname for r in logs.records], ["ERROR"])
        self.assertNotIn("203.0.113.9", logs.output[0])

    def test_other_routes_log_warning_once_a_minute(self):
        request = self.factory.post("/api/v1/courses/")
        with mock.patch.object(rlm, "cache", _down_cache()):
            with self.assertLogs(rlm.logger, level="WARNING") as logs:
                for _ in range(3):
                    self.mw(request)
                self.mw(self.factory.post("/api/v1/ai-coach/chat/"))
        # courses has no limiter, so only the AI route touches the cache: one WARNING
        self.assertEqual([r.levelname for r in logs.records], ["WARNING"])
        with mock.patch.object(rlm.time, "monotonic", return_value=rlm._last_warning[0] + 61):
            with mock.patch.object(rlm, "cache", _down_cache()):
                with self.assertLogs(rlm.logger, level="WARNING") as again:
                    self.mw(self.factory.post("/api/v1/ai-coach/chat/"))
        self.assertEqual(len(again.records), 1)

    def test_recovered_logs_info_once(self):
        request = self.factory.post("/api/v1/auth/login/")
        with mock.patch.object(rlm, "cache", _down_cache()):
            self.mw(request)
        store = {}
        cache = mock.Mock()
        cache.get.side_effect = lambda k, d=None: store.get(k, d)
        cache.set.side_effect = lambda k, v, t=None: store.__setitem__(k, v)
        with mock.patch.object(rlm, "cache", cache):
            with self.assertLogs(rlm.logger, level="INFO") as logs:
                self.mw(request)
                self.mw(request)
        recovered = [r for r in logs.records if "recovered" in r.getMessage()]
        self.assertEqual(len(recovered), 1)
        self.assertEqual(recovered[0].levelname, "INFO")


class ViewDecoratorCacheDownTests(_Base):
    def _down(self):
        return mock.patch("django_ratelimit.core.is_ratelimited", side_effect=ConnectionError("down"))

    def test_open_passes(self):
        with self._down():
            view = _view("open")
            self.assertEqual([_post(view).status_code for _ in range(10)], [200] * 10)

    def test_local_counts_and_blocks_the_6th_per_ip(self):
        with self._down():
            view = _view("local")
            codes = [_post(view, email=f"u{i}@x.y").status_code for i in range(6)]
        self.assertEqual(codes, [200] * 5 + [429])

    def test_local_counts_and_blocks_the_6th_per_account(self):
        with self._down():
            view = _view("local")
            codes = [_post(view, ip=f"203.0.113.{i + 1}").status_code for i in range(6)]
            response = _post(view, ip="203.0.113.99")
        self.assertEqual(codes, [200] * 5 + [429])
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response["Retry-After"], str(rlm.FALLBACK_AUTH_WINDOW))

    def test_local_without_account_rate_uses_own_rate_per_ip(self):
        with self._down():
            view = _view("local", account_rate=None)
            codes = [_post(view).status_code for _ in range(6)]
        self.assertEqual(codes, [200] * 5 + [429])

    def test_closed_returns_503_with_retry_after(self):
        with self._down():
            response = _post(_view("closed"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response["Retry-After"], str(rlm.CLOSED_RETRY_AFTER))

    def test_closed_logs_error(self):
        with self._down(), self.assertLogs(rlm.logger, level="WARNING") as logs:
            _post(_view("closed"))
        self.assertEqual(logs.records[0].levelname, "ERROR")

    def test_non_cache_exception_propagates(self):
        with mock.patch("django_ratelimit.core.is_ratelimited", side_effect=ValueError("bad rate")):
            with self.assertRaises(ValueError):
                _post(_view("local"))

    def test_recovered_after_view_check_works(self):
        with self._down():
            _post(_view("local"))
        with mock.patch("django_ratelimit.core.is_ratelimited", return_value=False):
            with self.assertLogs(rlm.logger, level="INFO") as logs:
                _post(_view("local"))
        self.assertTrue(any("recovered" in r.getMessage() for r in logs.records))


class RateLimiterTests(SimpleTestCase):
    def test_normal_cache_still_blocks(self):
        limiter = rlm.RateLimiter("cd_test", max_requests=1, window_seconds=60, block_duration=60)
        store = {}
        cache = mock.Mock()
        cache.get.side_effect = lambda k, d=None: store.get(k, d)
        cache.set.side_effect = lambda k, v, t=None: store.__setitem__(k, v)
        cache.incr.side_effect = lambda k: store.__setitem__(k, store[k] + 1)
        with mock.patch.object(rlm, "cache", cache):
            self.assertEqual(limiter.check_rate_limit("ip:1"), (True, 0))
            self.assertEqual(limiter.check_rate_limit("ip:1"), (False, 0))
