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
    "contact_form": "public contact form; ContactFormThrottle 5/hour per IP, length and email checks",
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
    "CookiePreferencesView": "cookie choice before sign in",
}
WRITE = {"POST", "PUT", "PATCH", "DELETE"}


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
            perms = (getattr(cb, "initkwargs", {}) or {}).get("permission_classes") or getattr(cls, "permission_classes", [])
            if not any(isinstance(x, type) and issubclass(x, AllowAny) for x in perms):
                continue
            actions = getattr(cb, "actions", None)
            methods = {m.upper() for m in actions} if actions else {
                m.upper() for m in getattr(cls, "http_method_names", []) if hasattr(cls, m)
            }
            if methods & WRITE:
                name = cls.__name__
                if name == "WrappedAPIView":
                    name = cb.__name__
                found.setdefault(name, set()).add(prefix + str(p.pattern))

    walk(get_resolver().url_patterns)
    return found


class PublicWriteEndpointsAreReviewed(TestCase):
    def test_every_public_write_endpoint_is_on_the_reviewed_list(self):
        found = public_write_views()
        unknown = sorted(set(found) - set(PUBLIC_WRITES))
        self.assertEqual(unknown, [], f"public write views not reviewed: { {k: sorted(found[k]) for k in unknown} }")

    def test_the_list_has_no_stale_entries(self):
        self.assertEqual(sorted(set(PUBLIC_WRITES) - set(public_write_views())), [])

    def test_no_view_imports_csrf_exempt(self):
        import pathlib
        root = pathlib.Path(__file__).resolve().parents[1]
        hits = [str(f) for f in root.rglob("*.py") if "tests" not in f.name and "csrf_exempt" in f.read_text()]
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
