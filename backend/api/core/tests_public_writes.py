"""EDU-SEC-11 part 1: every public (AllowAny) endpoint that accepts writes is on a reviewed list.

A new AllowAny view with POST/PUT/PATCH/DELETE fails this test until it is added here with a reason.
"""

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.permissions import AllowAny
from rest_framework.test import APIClient

# view name -> why it must be public. Each one is throttled (class, decorator or global anon rate).
PUBLIC_WRITES = {
    "UnsubscribeView": "one-click email unsubscribe (RFC 8058); signed 180-day token is the credential; only writes the owner's own opt-out",
    "contact_form": "public contact form; ContactFormThrottle 5/hour per IP, length and email checks",
    "csp_report": "browser CSP violation reports (P09-S2-T18); no authentication, CspReportThrottle 30/min per IP, 8 KB cap, hourly ceiling, stores rule, host and path only",
    "RateLimitedLoginView": "sign in",
    "CognitoRegisterView": "sign up",
    "CognitoVerifyEmailView": "email code before sign in",
    "CognitoResendCodeView": "resend email code",
    "CognitoLoginView": "sign in",
    "CognitoMFAVerifyView": "second factor during sign in",
    "CognitoForgotPasswordView": "password reset request",
    "CognitoResetPasswordView": "password reset with code",
    "GoogleSocialLoginView": "social sign in",
    "GitHubSocialLoginView": "social sign in",
    "ResetPasswordView": "password reset (CustomForgetPasswordSustained)",
    "RegisterView": "sign up",
    "VerifyEmailView": "email link before sign in",
    "ResendEmailVerificationView": "resend email link",
    "CoursePricingViewSet": "class is AllowAny for reads; get_permissions makes update_pricing CanEditPricing",
    "BundlePricingViewSet": "class is AllowAny for reads; get_permissions makes update_pricing CanEditPricing",
    "BundlePromotionViewSet": "apply only checks a code, never counts a use; PromotionApplyThrottle",
    "payment_webhook": "provider webhook; signature checked; PaymentWebhookIPThrottle",
    "CookiePreferencesView": "cookie choice before sign in; consent_id and policy_version length checks",
    "SessionCookieTokenRefreshView": "refresh from the cookie (permission_classes is empty); needs a valid refresh token, passes the SEC-10 session rules; ratelimit 30/min per IP",
}
WRITE = {"POST", "PUT", "PATCH", "DELETE"}
# The write methods each listed view may take without sign-in.
PUBLIC_WRITE_METHODS = {
    "CoursePricingViewSet": {"PATCH"},
    "BundlePricingViewSet": {"PATCH"},
    "CookiePreferencesView": {"POST"},
}


def _is_open(perms):
    """True for [] (nobody checked), AllowAny, or a composite that contains AllowAny."""
    if not perms:
        return True
    for x in perms:
        if isinstance(x, type) and issubclass(x, AllowAny):
            return True
        if not isinstance(x, type) and "AllowAny" in repr(getattr(x, "__dict__", x)):
            return True  # OperandHolder such as AllowAny | IsAdminUser
    return False


def public_write_views():
    found = {}

    def walk(patterns, prefix=""):
        for p in patterns:
            if isinstance(p, URLResolver):
                walk(p.url_patterns, prefix + str(p.pattern))
                continue
            if not isinstance(p, URLPattern):
                continue
            cb = p.callback
            cls = getattr(cb, "cls", None)
            if cls is None:
                continue
            initkw = getattr(cb, "initkwargs", {}) or {}
            perms = initkw["permission_classes"] if "permission_classes" in initkw else getattr(cls, "permission_classes", [])
            if not _is_open(perms):
                continue
            actions = getattr(cb, "actions", None)
            methods = {m.upper() for m in actions} if actions else {
                m.upper() for m in getattr(cls, "http_method_names", []) if hasattr(cls, m)
            }
            if methods & WRITE:
                name = cls.__name__
                if name == "WrappedAPIView":  # older DRF names the wrapper; newer uses the function name
                    name = cb.__name__
                found.setdefault(name, set()).update(methods & WRITE)

    walk(get_resolver().url_patterns)
    return found


class PublicWriteEndpointsAreReviewed(TestCase):
    def test_every_public_write_endpoint_is_on_the_reviewed_list(self):
        found = public_write_views()
        unknown = sorted(set(found) - set(PUBLIC_WRITES))
        self.assertEqual(unknown, [], f"public write views not reviewed: { {k: sorted(found[k]) for k in unknown} }")
        extra = {k: sorted(v - PUBLIC_WRITE_METHODS.get(k, {"POST"})) for k, v in found.items() if v - PUBLIC_WRITE_METHODS.get(k, {"POST"})}
        self.assertEqual(extra, {}, "a listed public view gained a write method that was not reviewed")

    def test_the_list_has_no_stale_entries(self):
        self.assertEqual(sorted(set(PUBLIC_WRITES) - set(public_write_views())), [])

    def test_no_view_imports_csrf_exempt(self):
        import pathlib
        root = pathlib.Path(__file__).resolve().parents[2]  # backend/ (api, config, services, middleware)
        hits = [str(f) for f in root.rglob("*.py")
                if "tests" not in f.name and "/.venv" not in str(f) and "site-packages" not in str(f) and "csrf_exempt" in f.read_text()]
        self.assertEqual(hits, [])


URL = "/api/v1/contact/"
GOOD = {"name": "Ann", "email": "ann@example.com", "subject": "Hi", "message": "Hello"}


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class ContactFormHardening(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_valid_message_is_accepted(self):
        self.assertEqual(self.client.post(URL, GOOD, format="json").status_code, 200)

    def test_bad_email_is_400(self):
        self.assertEqual(self.client.post(URL, {**GOOD, "email": "not-an-email"}, format="json").status_code, 400)

    def test_too_long_message_is_400(self):
        r = self.client.post(URL, {**GOOD, "message": "x" * 5001}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("message", r.json()["error"])

    def test_non_string_fields_are_400_not_500(self):
        self.assertEqual(self.client.post(URL, {**GOOD, "name": ["a"]}, format="json").status_code, 400)

    def test_subject_newlines_are_flattened(self):
        from django.core import mail
        self.client.post(URL, {**GOOD, "subject": "Hi\r\nBcc: x@example.com"}, format="json")
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn("\n", mail.outbox[0].subject)

    def test_sixth_message_in_an_hour_is_throttled(self):
        codes = [self.client.post(URL, GOOD, format="json").status_code for _ in range(6)]
        self.assertEqual(codes[:5], [200] * 5)
        self.assertEqual(codes[5], 429)


class SearchLimitValidation(TestCase):
    def test_bad_limit_is_400_not_500(self):
        self.assertEqual(APIClient().get("/api/v1/search/", {"q": "python", "limit": "abc"}).status_code, 400)


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class ReviewFindings(TestCase):
    """Security review of #60."""

    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_a_fake_x_forwarded_for_does_not_reset_the_contact_limit(self):
        codes = [
            self.client.post(URL, GOOD, format="json", HTTP_X_FORWARDED_FOR=f"10.0.0.{i}").status_code
            for i in range(6)
        ]
        self.assertEqual(codes[5], 429)

    def test_every_per_ip_throttle_ignores_x_forwarded_for(self):
        from django.test import RequestFactory

        from api.bundles.throttles import PromotionApplyThrottle
        from api.core.throttles import ClientIPAnonRateThrottle, ContactFormThrottle
        from api.payments.throttles import PaymentWebhookIPThrottle
        from api.users.throttles import CustomForgetPasswordSustained
        req = RequestFactory().post("/", HTTP_X_FORWARDED_FOR="6.6.6.6", REMOTE_ADDR="1.2.3.4")
        for cls in (PromotionApplyThrottle, PaymentWebhookIPThrottle, CustomForgetPasswordSustained,
                    ClientIPAnonRateThrottle, ContactFormThrottle):
            self.assertEqual(cls().get_ident(req), "1.2.3.4", cls.__name__)

    def test_global_throttles_in_production_use_the_client_ip_classes(self):
        import pathlib
        text = (pathlib.Path(__file__).resolve().parents[2] / "config/settings/production.py").read_text()
        self.assertIn("api.core.throttles.ClientIPAnonRateThrottle", text)
        self.assertNotIn("rest_framework.throttling.AnonRateThrottle", text)

    def test_a_json_array_body_is_400_not_500(self):
        self.assertEqual(self.client.post(URL, [1], format="json").status_code, 400)

    def test_mail_failure_is_503_not_a_false_success(self):
        from unittest import mock
        with mock.patch("api.core.views.send_mail", side_effect=OSError("smtp down")):
            self.assertEqual(self.client.post(URL, GOOD, format="json").status_code, 503)

    def test_health_check_shows_no_database_error_text(self):
        from unittest import mock

        from django.test import RequestFactory

        from api.core import views
        fake = mock.Mock()
        fake.ensure_connection.side_effect = Exception("host db-1 user admin")
        with mock.patch.object(views, "connection", fake):
            resp = views.health_check(RequestFactory().get("/api/v1/health/"))
            resp.render()
            body = resp.content.decode()
        self.assertIn('"database":"error"', body.replace(" ", ""))
        self.assertNotIn("db-1", body)
        self.assertNotIn("admin", body)

    def test_cookie_choice_rejects_long_values(self):
        url = "/api/v1/legal/cookie-preferences/"
        self.assertEqual(self.client.post(url, {"consent_id": "x" * 65}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"consent_id": "abc", "policy_version": "v" * 21}, format="json").status_code, 400)
        self.assertEqual(self.client.post(url, {"consent_id": "abc", "policy_version": "1"}, format="json").status_code, 201)


class PromotionCodesAreStaffOnly(TestCase):
    def setUp(self):
        from datetime import timedelta

        from django.utils import timezone

        from api.bundles.models import BundlePromotion
        fields = {f.name for f in BundlePromotion._meta.get_fields()}
        kwargs = {"name": "Secret", "promotion_type": "percentage", "discount_value": 10, "code": "SECRET50",
                  "start_date": timezone.now() - timedelta(days=1), "end_date": timezone.now() + timedelta(days=1),
                  "is_active": True, "max_uses": 5}
        self.promo = BundlePromotion.objects.create(**{k: v for k, v in kwargs.items() if k in fields})

    def _list(self, client, **params):
        r = client.get("/api/v1/bundles/promotions/", params)
        self.assertEqual(r.status_code, 200, r.content)
        data = r.json()
        return data["results"] if isinstance(data, dict) and "results" in data else data

    def test_strangers_do_not_see_codes_or_use_counts(self):
        rows = self._list(APIClient())
        self.assertTrue(rows)
        for key in ("code", "max_uses", "uses_count"):
            self.assertNotIn(key, rows[0])

    def test_strangers_cannot_look_up_by_code(self):
        rows_with = self._list(APIClient(), code="SECRET50")
        rows_wrong = self._list(APIClient(), code="WRONG")
        self.assertEqual(len(rows_with), len(rows_wrong))  # the filter is ignored, so it tells nothing

    def test_staff_still_see_codes(self):
        from django.contrib.auth import get_user_model
        staff = get_user_model().objects.create_user(email="s9@t.com", password="Str0ng-Test-Pass!42", is_staff=True)
        c = APIClient()
        c.force_authenticate(staff)
        self.assertEqual(self._list(c, code="SECRET50")[0]["code"], "SECRET50")


class TrustedProxyOnly(TestCase):
    """Security judge on #60: X-Real-IP counts only when the peer is our nginx (TRUSTED_PROXY_IPS)."""

    def _req(self, remote, real):
        from django.test import RequestFactory
        return RequestFactory().get("/", REMOTE_ADDR=remote, HTTP_X_REAL_IP=real)

    def test_x_real_ip_from_the_trusted_proxy_is_used(self):
        from api.core.decorators import client_ip
        self.assertEqual(client_ip(self._req("127.0.0.1", "203.0.113.7")), "203.0.113.7")

    def test_x_real_ip_from_any_other_peer_is_ignored(self):
        from api.core.decorators import client_ip
        self.assertEqual(client_ip(self._req("198.51.100.20", "203.0.113.7")), "198.51.100.20")

    @override_settings(TRUSTED_PROXY_IPS=["172.17.0.0/16"])  # a Docker bridge range
    def test_trusted_list_is_a_setting(self):
        from api.core.decorators import client_ip
        self.assertEqual(client_ip(self._req("172.17.0.1", "203.0.113.7")), "203.0.113.7")
        self.assertEqual(client_ip(self._req("127.0.0.1", "203.0.113.7")), "127.0.0.1")

    def test_audit_rows_use_the_same_rule(self):
        from api.core.audit import audit_client_ip
        self.assertEqual(audit_client_ip(self._req("198.51.100.20", "203.0.113.7")), "198.51.100.20")
        self.assertEqual(audit_client_ip(self._req("127.0.0.1", "203.0.113.7")), "203.0.113.7")

    @override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
    def test_a_direct_caller_cannot_reset_the_contact_limit_with_x_real_ip(self):
        cache.clear()
        client = APIClient(REMOTE_ADDR="198.51.100.20")
        codes = [client.post(URL, GOOD, format="json", HTTP_X_REAL_IP=f"10.0.0.{i}").status_code for i in range(6)]
        self.assertEqual(codes[5], 429)
