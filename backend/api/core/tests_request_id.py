"""Tests for middleware.request_id (P09 T5)."""

import logging
import re
import uuid

from django.conf import settings
from django.http import HttpResponse
from django.test import Client, RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import path

from middleware.request_id import RequestIDFilter, RequestIDMiddleware, get_request_id

SAFE = re.compile(r"[A-Za-z0-9-]{8,64}")
LOG = logging.getLogger("tests.request_id")


def ok_view(request):
    LOG.warning("inside view")
    return HttpResponse(request.request_id)


def boom_view(request):
    raise RuntimeError("boom")


urlpatterns = [
    path("ok/", ok_view),
    path("boom/", boom_view),
]


def is_uuid4(value):
    try:
        return uuid.UUID(value).version == 4 and str(uuid.UUID(value)) == value
    except ValueError:
        return False


@override_settings(ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"])
class RequestIDMiddlewareTests(TestCase):
    def setUp(self):
        self.client = Client(raise_request_exception=False)

    def get(self, rid=None, url="/ok/"):
        extra = {} if rid is None else {"HTTP_X_REQUEST_ID": rid}
        return self.client.get(url, **extra)

    def test_in_settings_after_security_middleware(self):
        mw = settings.MIDDLEWARE
        self.assertEqual(mw.index("middleware.request_id.RequestIDMiddleware"), mw.index("django.middleware.security.SecurityMiddleware") + 1)

    def test_valid_incoming_id_is_kept(self):
        for rid in ["abcdefgh", "A1b2-C3d4-E5f6", "a" * 64, "123e4567-e89b-12d3-a456-426614174000"]:
            with self.subTest(rid=rid):
                r = self.get(rid)
                self.assertEqual(r["X-Request-ID"], rid)
                self.assertEqual(r.content.decode(), rid)  # stored on request

    def test_missing_id_gets_uuid4(self):
        r = self.get()
        self.assertTrue(is_uuid4(r["X-Request-ID"]))

    def test_bad_incoming_ids_are_replaced(self):
        bad = {
            "empty": "",
            "too short (7)": "abcdefg",
            "too long (65)": "a" * 65,
            "space": "abcd efgh",
            "leading space": " abcdefgh",
            "trailing newline": "abcdefgh\n",
            "embedded newline": "abcd\nefgh",
            "crlf injection": "abcdefgh\r\nSet-Cookie: x=1",
            "header injection text": "abcdefgh: Set-Cookie=evil",
            "unicode letters": "abcdefgh\u00e9\u00e9",
            "arabic": "\u0645\u0639\u0631\u0641\u0645\u0639\u0631\u0641",
            "underscore": "abcd_efgh",
            "dot": "abcd.efgh",
            "slash": "abcd/efgh",
            "angle brackets": "<script>alert(1)</script>",
            "nul byte": "abcdefgh\x00",
        }
        for name, rid in bad.items():
            with self.subTest(name=name):
                try:
                    r = self.get(rid)
                except ValueError:
                    continue  # server layer itself refused the value
                out = r["X-Request-ID"]
                self.assertNotEqual(out, rid)
                self.assertTrue(is_uuid4(out), out)
                self.assertNotIn("Set-Cookie", r)

    def test_header_on_200_404_and_500(self):
        for url, status in [("/ok/", 200), ("/missing/", 404), ("/boom/", 500)]:
            with self.subTest(url=url):
                r = self.get("req-id-12345", url=url)
                self.assertEqual(r.status_code, status)
                self.assertEqual(r["X-Request-ID"], "req-id-12345")

    def test_each_request_gets_its_own_id(self):
        self.assertNotEqual(self.get()["X-Request-ID"], self.get()["X-Request-ID"])

    def test_log_record_has_request_id_during_request(self):
        handler = logging.Handler()
        seen = []
        handler.emit = lambda record: seen.append(record)
        handler.addFilter(RequestIDFilter())
        LOG.addHandler(handler)
        self.addCleanup(LOG.removeHandler, handler)
        self.get("log-id-12345")
        self.assertEqual([r.request_id for r in seen], ["log-id-12345"])

    def test_context_is_reset_after_request(self):
        self.get("reset-id-123")
        self.assertEqual(get_request_id(), "-")


class RequestIDFilterTests(SimpleTestCase):
    def test_default_is_dash_without_request(self):
        record = logging.LogRecord("x", logging.INFO, __file__, 1, "msg", None, None)
        self.assertTrue(RequestIDFilter().filter(record))
        self.assertEqual(record.request_id, "-")

    def test_middleware_without_django_stack(self):
        seen = {}

        def view(request):
            seen["id"] = get_request_id()
            return HttpResponse("x")

        request = RequestFactory().get("/", HTTP_X_REQUEST_ID="factory-id-1")
        response = RequestIDMiddleware(view)(request)
        self.assertEqual(seen["id"], "factory-id-1")
        self.assertEqual(response["X-Request-ID"], "factory-id-1")
