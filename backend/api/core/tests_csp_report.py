"""P09-S2-T18: CSP report-only header and the report endpoint."""

import json

from django.core.cache import cache
from django.test import Client, TestCase, override_settings

from api.core.models import CspReport

URL = "/api/v1/ops/csp-report/"
HEADER = "Content-Security-Policy-Report-Only"
LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
LEGACY = {"csp-report": {
    "document-uri": "https://edu.usamif.com/courses/1?token=secret#x",
    "violated-directive": "script-src-elem",
    "blocked-uri": "https://evil.example.net/a/b.js?q=secret",
    "disposition": "report",
    "script-sample": "alert('secret')",
}}


def send(client, payload, ctype="application/csp-report"):
    body = payload if isinstance(payload, (bytes, str)) else json.dumps(payload)
    return client.post(URL, data=body, content_type=ctype)


@override_settings(CACHES=LOCMEM)
class HeaderTests(TestCase):
    def test_header_is_present_and_points_at_the_endpoint(self):
        r = Client().get("/api/v1/health/")
        value = r[HEADER]
        self.assertIn("default-src 'self'", value)
        self.assertIn("object-src 'none'", value)
        self.assertTrue(value.endswith(f"report-uri {URL}"))

    def test_enforcing_header_is_never_set(self):
        self.assertNotIn("Content-Security-Policy", Client().get("/api/v1/health/"))

    @override_settings(CSP_REPORT_ONLY_ENABLED=False)
    def test_switch_off_removes_the_header(self):
        self.assertNotIn(HEADER, Client().get("/api/v1/health/"))

    @override_settings(CSP_REPORT_ONLY_POLICY="")
    def test_empty_policy_sets_no_header(self):
        self.assertNotIn(HEADER, Client().get("/api/v1/health/"))


@override_settings(CACHES=LOCMEM)
class ReportEndpointTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_anonymous_legacy_report_is_stored_without_query_or_sample(self):
        r = send(Client(), LEGACY)
        self.assertEqual(r.status_code, 204)
        row = CspReport.objects.get()
        self.assertEqual(row.directive, "script-src-elem")
        self.assertEqual(row.blocked, "https://evil.example.net")
        self.assertEqual(row.document_path, "/courses/1")
        dump = " ".join(str(v) for v in (row.directive, row.blocked, row.document_path, row.disposition))
        self.assertNotIn("secret", dump)

    def test_reporting_api_format_is_stored(self):
        payload = [{"type": "csp-violation", "body": {
            "effectiveDirective": "img-src", "blockedURL": "inline", "documentURL": "https://edu.usamif.com/x"}}]
        self.assertEqual(send(Client(), payload, "application/reports+json").status_code, 204)
        row = CspReport.objects.get()
        self.assertEqual((row.directive, row.blocked, row.document_path), ("img-src", "inline", "/x"))

    def test_signed_in_cookie_is_ignored(self):
        c = Client()
        c.cookies["sessionid"] = "x"
        c.cookies["ecomm-auth"] = "not-a-token"
        self.assertEqual(send(c, LEGACY).status_code, 204)

    def test_junk_is_400_and_stores_nothing(self):
        for body in ("not json", "[]", "{}", '{"csp-report": 5}', '{"csp-report": {"blocked-uri": "x"}}', "\xff"):
            self.assertEqual(send(Client(), body).status_code, 400, body)
        self.assertEqual(CspReport.objects.count(), 0)

    def test_oversize_body_is_413(self):
        self.assertEqual(send(Client(), "x" * 9000).status_code, 413)
        self.assertEqual(CspReport.objects.count(), 0)

    def test_fields_are_capped_and_control_characters_removed(self):
        rep = {"csp-report": {"violated-directive": "a\nb" + "d" * 500, "blocked-uri": "x" * 3000,
                              "document-uri": "https://h/" + "p" * 3000}}
        self.assertEqual(send(Client(), rep).status_code, 204)
        row = CspReport.objects.get()
        self.assertEqual(len(row.directive), 80)
        self.assertNotIn("\n", row.directive)
        self.assertLessEqual(len(row.blocked), 40)
        self.assertLessEqual(len(row.document_path), 200)

    def test_get_is_refused(self):
        self.assertEqual(Client().get(URL).status_code, 405)

    def test_rate_limit_per_client_ip(self):
        codes = [send(Client(), LEGACY).status_code for _ in range(31)]
        self.assertEqual(codes[:30], [204] * 30)
        self.assertEqual(codes[30], 429)
        self.assertEqual(CspReport.objects.count(), 30)

    def test_hourly_ceiling_stops_storing_but_still_answers(self):
        cache.set("csp_report_hour", 600, 3600)
        self.assertEqual(send(Client(), LEGACY).status_code, 204)
        self.assertEqual(CspReport.objects.count(), 0)

    def test_origin_check_does_not_refuse_a_cookie_report_in_enforce_mode(self):
        with override_settings(ORIGIN_CHECK_MODE="enforce", CSRF_TRUSTED_ORIGINS=["https://edu.usamif.com"]):
            c = Client()
            c.cookies["sessionid"] = "x"
            self.assertEqual(send(c, LEGACY).status_code, 204)
