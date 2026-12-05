"""ADR-P09-005 (P00 F-10): rate limits fail open, with one warning a minute, when the cache is down."""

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


class CacheDownTests(SimpleTestCase):
    def setUp(self):
        rlm._last_warning[0] = float("-inf")
        self.factory = RequestFactory()
        self.mw = rlm.RateLimitMiddleware(lambda request: JsonResponse({"ok": True}))

    def test_login_and_normal_routes_pass_without_500(self):
        with mock.patch.object(rlm, "cache", _down_cache()):
            for path in ("/api/v1/auth/login/", "/api/v1/ai/chat/", "/api/v1/courses/"):
                response = self.mw(self.factory.post(path))
                self.assertEqual(response.status_code, 200, path)

    def test_warning_once_per_minute_without_client_data(self):
        request = self.factory.post("/api/v1/auth/login/", REMOTE_ADDR="203.0.113.9")
        with mock.patch.object(rlm, "cache", _down_cache()):
            with self.assertLogs(rlm.logger, level="WARNING") as logs:
                for _ in range(5):
                    self.mw(request)
            self.assertEqual(len(logs.records), 1)
            self.assertNotIn("203.0.113.9", logs.output[0])
            with mock.patch.object(rlm.time, "monotonic", return_value=rlm._last_warning[0] + 61):
                with self.assertLogs(rlm.logger, level="WARNING") as again:
                    self.mw(request)
            self.assertEqual(len(again.records), 1)

    def test_view_decorator_passes_when_cache_raises(self):
        class V(APIView):
            authentication_classes = []
            permission_classes = []

            @ratelimit_view(key="ip", rate="5/m", method="POST", account_rate="10/15m")
            def post(self, request):
                return Response({"ok": True})

        request = APIRequestFactory().post("/x/", {"email": "a@b.c"}, format="json")
        with mock.patch("django_ratelimit.core.is_ratelimited", side_effect=ConnectionError("down")):
            response = V.as_view()(request)
        self.assertEqual(response.status_code, 200)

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
