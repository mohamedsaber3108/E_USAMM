"""T-08: anonymous access to every legal route, and the cookie-preference owner rule."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.legal.models import CookieConsent

User = get_user_model()


class LegalPublicRoutesTest(TestCase):
    def setUp(self):
        self.anon = APIClient()

    def test_public_reads_return_200(self):
        for url in (
            "/api/v1/legal/policies/current/",
            "/api/v1/legal/consent-purposes/",
            "/api/v1/legal/cookie-categories/",
            "/api/v1/legal/processors/",
            "/api/v1/legal/cookie-preferences/",
        ):
            self.assertEqual(self.anon.get(url).status_code, 200, url)

    def test_unknown_policy_is_404(self):
        self.assertEqual(self.anon.get("/api/v1/legal/policies/nope/").status_code, 404)

    def test_user_routes_need_login(self):
        for method, url in (
            ("post", "/api/v1/legal/policies/accept/"),
            ("get", "/api/v1/legal/me/acceptances/"),
            ("get", "/api/v1/legal/consent/"),
            ("put", "/api/v1/legal/consent/"),
            ("get", "/api/v1/legal/privacy-requests/"),
            ("post", "/api/v1/legal/privacy-requests/"),
            ("get", "/api/v1/legal/privacy-requests/1/"),
        ):
            resp = getattr(self.anon, method)(url, data={}, format="json") if method != "get" else self.anon.get(url)
            self.assertEqual(resp.status_code, 401, f"{method} {url}")

    def test_anonymous_cookie_choice_round_trip(self):
        resp = self.anon.post(
            "/api/v1/legal/cookie-preferences/",
            data={"consent_id": "anon-1", "analytics": True}, format="json",
        )
        self.assertEqual(resp.status_code, 201)
        got = self.anon.get("/api/v1/legal/cookie-preferences/?consent_id=anon-1").json()
        self.assertTrue(got["set"])
        self.assertTrue(got["analytics"])

    # Changed: a signed-in user's record is not readable by consent_id alone.
    def test_user_cookie_record_not_readable_by_consent_id(self):
        user = User.objects.create_user(email="c@test.com", password="pw12345!")
        CookieConsent.objects.create(user=user, consent_id="owned-1", analytics=True)
        got = self.anon.get("/api/v1/legal/cookie-preferences/?consent_id=owned-1").json()
        self.assertFalse(got["set"])
        self.assertFalse(got["analytics"])
        owner = APIClient()
        owner.force_authenticate(user=user)
        self.assertTrue(owner.get("/api/v1/legal/cookie-preferences/").json()["analytics"])
