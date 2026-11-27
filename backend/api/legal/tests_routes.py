"""Route tests for the legal app (T-07 slice 2). Fixtures only, no network."""

import datetime

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.legal.models import (
    ConsentPurpose, ConsentRecord, CookieCategory, CookieConsent, CookieDefinition,
    LegalAuditLog, Policy, PolicyVersion, PrivacyRequest, PrivacyRequestEvent,
    Processor, UserPolicyAcceptance,
)

User = get_user_model()
BASE = "/api/v1/legal/"


class LegalBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Drop rows seeded by migrations so counts are exact.
        for model in (UserPolicyAcceptance, PolicyVersion, Policy, ConsentRecord, ConsentPurpose,
                      CookieConsent, CookieDefinition, CookieCategory, Processor):
            model.objects.all().delete()

        cls.user = User.objects.create_user("l1@example.com", "pw-12345-xx", first_name="A", last_name="B")
        cls.other = User.objects.create_user("l2@example.com", "pw-12345-xx", first_name="C", last_name="D")
        cls.staff = User.objects.create_user(
            "ls@example.com", "pw-12345-xx", first_name="S", last_name="T", is_staff=True
        )

        cls.terms = Policy.objects.create(policy_type="terms", slug="terms", requires_acceptance=True)
        cls.privacy = Policy.objects.create(policy_type="privacy", slug="privacy")
        cls.off = Policy.objects.create(policy_type="cookies", slug="cookies", is_active=False)

        d = datetime.date
        cls.terms_old = PolicyVersion.objects.create(
            policy=cls.terms, version="1.0.0", title="Terms old", body="old", status="published",
            effective_date=d(2024, 1, 1))
        cls.terms_new = PolicyVersion.objects.create(
            policy=cls.terms, version="2.0.0", title="Terms new", body="new", status="published",
            effective_date=d(2025, 1, 1))
        cls.terms_ar = PolicyVersion.objects.create(
            policy=cls.terms, version="2.0.0", language="ar", title="الشروط", body="ar", status="published",
            effective_date=d(2025, 1, 1))
        cls.terms_eg = PolicyVersion.objects.create(
            policy=cls.terms, version="2.0.0", jurisdiction="EG", title="Terms EG", body="eg",
            status="published", effective_date=d(2025, 1, 1))
        cls.terms_draft = PolicyVersion.objects.create(
            policy=cls.terms, version="3.0.0", title="Terms DRAFT", body="draft-text", status="draft",
            effective_date=d(2026, 1, 1))
        cls.privacy_draft = PolicyVersion.objects.create(
            policy=cls.privacy, version="1.0.0", title="Privacy draft", body="x", status="draft")
        cls.cookie_v = PolicyVersion.objects.create(
            policy=cls.off, version="1.0.0", title="Cookie", body="x", status="published")

    def setUp(self):
        self.client = APIClient()

    def login(self, user=None):
        self.client.force_authenticate(user or self.user)


class PoliciesCurrentTests(LegalBase):
    url = BASE + "policies/current/"

    def test_public_gets_only_published_latest_default_versions(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["language"], "en")
        self.assertFalse(body["preview"])
        self.assertEqual([p["id"] for p in body["policies"]], [self.terms_new.id])
        self.assertNotIn("DRAFT", r.content.decode())

    def test_arabic_by_query_and_header(self):
        for r in (self.client.get(self.url, {"lang": "ar"}),
                  self.client.get(self.url, HTTP_ACCEPT_LANGUAGE="ar")):
            self.assertEqual([p["id"] for p in r.json()["policies"]], [self.terms_ar.id])

    def test_jurisdiction_prefers_exact_match(self):
        r = self.client.get(self.url, {"jurisdiction": "EG"})
        self.assertEqual([p["id"] for p in r.json()["policies"]], [self.terms_eg.id])

    def test_unknown_jurisdiction_falls_back_to_default(self):
        r = self.client.get(self.url, {"jurisdiction": "ZZ"})
        self.assertEqual([p["id"] for p in r.json()["policies"]], [self.terms_new.id])

    def test_preview_ignored_for_anonymous_and_normal_user(self):
        self.assertFalse(self.client.get(self.url, {"preview": "1"}).json()["preview"])
        self.login()
        r = self.client.get(self.url, {"preview": "1"})
        self.assertFalse(r.json()["preview"])
        self.assertNotIn("DRAFT", r.content.decode())

    def test_preview_shows_drafts_to_staff(self):
        self.login(self.staff)
        r = self.client.get(self.url, {"preview": "1"})
        body = r.json()
        self.assertTrue(body["preview"])
        ids = {p["id"] for p in body["policies"]}
        self.assertIn(self.privacy_draft.id, ids)
        self.assertIn(self.terms_draft.id, ids)

    def test_inactive_policy_is_not_listed(self):
        ids = {p["id"] for p in self.client.get(self.url).json()["policies"]}
        self.assertNotIn(self.cookie_v.id, ids)


class PolicyDetailTests(LegalBase):
    def url(self, slug):
        return f"{BASE}policies/{slug}/"

    def test_returns_latest_published(self):
        r = self.client.get(self.url("terms"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["id"], self.terms_new.id)
        self.assertEqual(r.json()["policy_type"], "terms")
        self.assertTrue(r.json()["requires_acceptance"])

    def test_arabic(self):
        self.assertEqual(self.client.get(self.url("terms"), {"lang": "ar"}).json()["id"], self.terms_ar.id)

    def test_unknown_slug_404(self):
        self.assertEqual(self.client.get(self.url("nope")).status_code, 404)

    def test_inactive_policy_404(self):
        self.assertEqual(self.client.get(self.url("cookies")).status_code, 404)

    def test_policy_with_only_draft_is_404_for_public(self):
        r = self.client.get(self.url("privacy"))
        self.assertEqual(r.status_code, 404)
        self.assertNotIn("Privacy draft", r.content.decode())

    def test_draft_visible_to_staff_preview_only(self):
        self.assertEqual(self.client.get(self.url("privacy"), {"preview": "1"}).status_code, 404)
        self.login()
        self.assertEqual(self.client.get(self.url("privacy"), {"preview": "1"}).status_code, 404)
        self.login(self.staff)
        r = self.client.get(self.url("privacy"), {"preview": "1"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["id"], self.privacy_draft.id)


class AcceptPolicyTests(LegalBase):
    url = BASE + "policies/accept/"

    def test_no_auth(self):
        r = self.client.post(self.url, {"policy_version_id": self.terms_new.id}, format="json")
        self.assertIn(r.status_code, (401, 403))
        self.assertEqual(UserPolicyAcceptance.objects.count(), 0)

    def test_accept_creates_row(self):
        self.login()
        r = self.client.post(
            self.url, {"policy_version_id": self.terms_eg.id, "method": "checkout"}, format="json")
        self.assertEqual(r.status_code, 201)
        a = UserPolicyAcceptance.objects.get()
        self.assertEqual((a.user_id, a.policy_version_id, a.method, a.jurisdiction),
                         (self.user.id, self.terms_eg.id, "checkout", "EG"))
        self.assertEqual(r.json()["policy_type"], "terms")

    def test_default_method_is_signup(self):
        self.login()
        self.client.post(self.url, {"policy_version_id": self.terms_new.id}, format="json")
        self.assertEqual(UserPolicyAcceptance.objects.get().method, "signup")

    def test_accepting_twice_is_idempotent(self):
        self.login()
        first = self.client.post(self.url, {"policy_version_id": self.terms_new.id}, format="json")
        second = self.client.post(self.url, {"policy_version_id": self.terms_new.id, "method": "x"}, format="json")
        self.assertEqual((first.status_code, second.status_code), (201, 200))
        self.assertEqual(UserPolicyAcceptance.objects.count(), 1)
        self.assertEqual(UserPolicyAcceptance.objects.get().method, "signup")

    def test_bad_input(self):
        self.login()
        for body in ({}, {"policy_version_id": "abc"}, {"policy_version_id": None}):
            self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400, body)
        self.assertEqual(UserPolicyAcceptance.objects.count(), 0)

    def test_unknown_version_404(self):
        self.login()
        r = self.client.post(self.url, {"policy_version_id": 999999}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_two_users_get_separate_rows(self):
        for u in (self.user, self.other):
            self.login(u)
            self.client.post(self.url, {"policy_version_id": self.terms_new.id}, format="json")
        self.assertEqual(UserPolicyAcceptance.objects.count(), 2)

    def test_draft_version_can_be_accepted_current_behaviour(self):
        # Records current behaviour: any version id, even a draft, can be "accepted".
        self.login()
        r = self.client.post(self.url, {"policy_version_id": self.terms_draft.id}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertTrue(UserPolicyAcceptance.objects.filter(policy_version=self.terms_draft).exists())


class MyAcceptancesTests(LegalBase):
    url = BASE + "me/acceptances/"

    def test_no_auth(self):
        self.assertIn(self.client.get(self.url).status_code, (401, 403))

    def test_lists_only_mine(self):
        UserPolicyAcceptance.objects.create(user=self.user, policy_version=self.terms_new)
        UserPolicyAcceptance.objects.create(user=self.other, policy_version=self.terms_old)
        self.login()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        rows = r.json()["results"]
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["policy_type"], rows[0]["version"]), ("terms", "2.0.0"))


class ConsentPurposesTests(LegalBase):
    url = BASE + "consent-purposes/"

    def test_public_lists_active_only(self):
        ConsentPurpose.objects.create(code="mkt", name="Marketing")
        ConsentPurpose.objects.create(code="old", name="Old", is_active=False)
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([p["code"] for p in r.json()["results"]], ["mkt"])


class ConsentTests(LegalBase):
    url = BASE + "consent/"

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.mkt = ConsentPurpose.objects.create(code="mkt", name="Marketing", optional=True)
        cls.core = ConsentPurpose.objects.create(code="core", name="Core", optional=False)
        ConsentPurpose.objects.create(code="old", name="Old", is_active=False)

    def test_no_auth_get_and_put(self):
        self.assertIn(self.client.get(self.url).status_code, (401, 403))
        r = self.client.put(self.url, {"purpose": "mkt", "granted": True}, format="json")
        self.assertIn(r.status_code, (401, 403))
        self.assertEqual(ConsentRecord.objects.count(), 0)

    def test_get_state_defaults_to_not_granted(self):
        self.login()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        state = {row["code"]: row["granted"] for row in r.json()}
        self.assertEqual(state, {"core": False, "mkt": False})

    def test_grant_writes_record_and_audit_row(self):
        self.login()
        r = self.client.put(self.url, {"purpose": "mkt", "granted": True}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"purpose": "mkt", "granted": True})
        rec = ConsentRecord.objects.get()
        self.assertEqual((rec.user_id, rec.status, rec.superseded_at), (self.user.id, "granted", None))
        log = LegalAuditLog.objects.get()
        self.assertEqual((log.actor_id, log.action), (self.user.id, "consent_granted"))
        state = {row["code"]: row["granted"] for row in self.client.get(self.url).json()}
        self.assertTrue(state["mkt"])

    def test_withdraw_supersedes_old_record_and_keeps_history(self):
        self.login()
        self.client.put(self.url, {"purpose": "mkt", "granted": True}, format="json")
        self.client.put(self.url, {"purpose": "mkt", "granted": False}, format="json")
        recs = ConsentRecord.objects.order_by("id")
        self.assertEqual(recs.count(), 2)
        self.assertIsNotNone(recs[0].superseded_at)
        self.assertIsNone(recs[1].superseded_at)
        self.assertEqual(recs[1].status, "withdrawn")
        self.assertEqual(list(LegalAuditLog.objects.order_by("id").values_list("action", flat=True)),
                         ["consent_granted", "consent_withdrawn"])
        state = {row["code"]: row["granted"] for row in self.client.get(self.url).json()}
        self.assertFalse(state["mkt"])

    def test_required_purpose_cannot_be_withdrawn(self):
        self.login()
        r = self.client.put(self.url, {"purpose": "core", "granted": False}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(ConsentRecord.objects.count(), 0)
        self.assertEqual(LegalAuditLog.objects.count(), 0)

    def test_required_purpose_can_be_granted(self):
        self.login()
        r = self.client.put(self.url, {"purpose": "core", "granted": True}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_unknown_or_inactive_purpose_404(self):
        self.login()
        for code in ("nope", "old"):
            r = self.client.put(self.url, {"purpose": code, "granted": True}, format="json")
            self.assertEqual(r.status_code, 404, code)

    def test_bad_input_400(self):
        self.login()
        for body in ({}, {"purpose": "mkt"}, {"granted": True}, {"purpose": "mkt", "granted": "maybe"},
                     {"purpose": "bad code!", "granted": True}):
            self.assertEqual(self.client.put(self.url, body, format="json").status_code, 400, body)
        self.assertEqual(ConsentRecord.objects.count(), 0)

    def test_consent_is_per_user(self):
        self.login(self.user)
        self.client.put(self.url, {"purpose": "mkt", "granted": True}, format="json")
        self.login(self.other)
        state = {row["code"]: row["granted"] for row in self.client.get(self.url).json()}
        self.assertFalse(state["mkt"])

    def test_post_not_allowed(self):
        self.login()
        self.assertEqual(self.client.post(self.url, {}, format="json").status_code, 405)


class CookieCategoriesTests(LegalBase):
    def test_public_lists_categories_with_cookies(self):
        cat = CookieCategory.objects.create(code="analytics", name="Analytics", display_order=2)
        CookieCategory.objects.create(code="necessary", name="Necessary", always_on=True, display_order=1)
        CookieDefinition.objects.create(category=cat, name="_ga", provider="G")
        r = self.client.get(BASE + "cookie-categories/")
        self.assertEqual(r.status_code, 200)
        rows = r.json()["results"]
        self.assertEqual([c["code"] for c in rows], ["necessary", "analytics"])
        self.assertTrue(rows[0]["always_on"])
        self.assertEqual([c["name"] for c in rows[1]["cookies"]], ["_ga"])


class CookiePreferencesTests(LegalBase):
    url = BASE + "cookie-preferences/"

    def test_get_with_nothing_saved(self):
        r = self.client.get(self.url, {"consent_id": "anon-1"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"preferences": False, "analytics": False, "marketing": False, "set": False})

    def test_anonymous_post_requires_consent_id(self):
        for body in ({}, {"consent_id": ""}):
            self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400)
        self.assertEqual(CookieConsent.objects.count(), 0)

    def test_anonymous_save_then_read_back(self):
        r = self.client.post(
            self.url, {"consent_id": "anon-1", "analytics": True, "policy_version": "1.2"}, format="json")
        self.assertEqual(r.status_code, 201)
        c = CookieConsent.objects.get()
        self.assertEqual((c.user_id, c.consent_id, c.analytics, c.marketing, c.preferences, c.policy_version),
                         (None, "anon-1", True, False, False, "1.2"))
        got = self.client.get(self.url, {"consent_id": "anon-1"}).json()
        self.assertTrue(got["set"])
        self.assertTrue(got["analytics"])
        self.assertFalse(got["marketing"])

    def test_reading_other_consent_id_does_not_return_it(self):
        self.client.post(self.url, {"consent_id": "anon-1", "marketing": True}, format="json")
        got = self.client.get(self.url, {"consent_id": "anon-2"}).json()
        self.assertFalse(got["set"])
        self.assertFalse(got["marketing"])

    def test_latest_choice_wins(self):
        self.client.post(self.url, {"consent_id": "a", "analytics": True}, format="json")
        self.client.post(self.url, {"consent_id": "a", "analytics": False}, format="json")
        self.assertEqual(CookieConsent.objects.count(), 2)
        self.assertFalse(self.client.get(self.url, {"consent_id": "a"}).json()["analytics"])

    def test_logged_in_post_without_consent_id_uses_user_id(self):
        self.login()
        r = self.client.post(self.url, {"marketing": True}, format="json")
        self.assertEqual(r.status_code, 201)
        c = CookieConsent.objects.get()
        self.assertEqual((c.user_id, c.consent_id, c.marketing), (self.user.id, f"user-{self.user.id}", True))

    def test_logged_in_get_ignores_other_users_record(self):
        CookieConsent.objects.create(user=self.other, consent_id="o", analytics=True)
        self.login()
        self.assertFalse(self.client.get(self.url).json()["set"])


class PrivacyRequestTests(LegalBase):
    url = BASE + "privacy-requests/"

    def detail(self, pk):
        return f"{self.url}{pk}/"

    def test_no_auth(self):
        self.assertIn(self.client.get(self.url).status_code, (401, 403))
        r = self.client.post(self.url, {"request_type": "access"}, format="json")
        self.assertIn(r.status_code, (401, 403))
        self.assertEqual(PrivacyRequest.objects.count(), 0)

    def test_access_request_stays_submitted(self):
        self.login()
        r = self.client.post(self.url, {"request_type": "access", "details": "pls"}, format="json")
        self.assertEqual(r.status_code, 201)
        req = PrivacyRequest.objects.get()
        self.assertEqual((req.user_id, req.request_type, req.status, req.details),
                         (self.user.id, "access", "submitted", "pls"))
        self.assertEqual(list(req.events.values_list("event", flat=True)), ["submitted"])
        log = LegalAuditLog.objects.get()
        self.assertEqual((log.actor_id, log.action), (self.user.id, "privacy_request_access"))

    def test_deletion_and_export_go_to_identity_check(self):
        self.login()
        for kind in ("deletion", "export"):
            r = self.client.post(self.url, {"request_type": kind}, format="json")
            self.assertEqual(r.status_code, 201, kind)
            self.assertEqual(r.json()["status"], "verifying")
        for req in PrivacyRequest.objects.all():
            self.assertEqual(req.status, "verifying")
            self.assertEqual(list(req.events.order_by("id").values_list("event", flat=True)),
                             ["submitted", "identity_verification_required"])

    def test_client_cannot_set_status_or_jurisdiction(self):
        self.login()
        r = self.client.post(
            self.url, {"request_type": "access", "status": "completed", "jurisdiction": "EG",
                       "user": self.other.id}, format="json")
        self.assertEqual(r.status_code, 201)
        req = PrivacyRequest.objects.get()
        self.assertEqual((req.status, req.jurisdiction, req.user_id), ("submitted", "default", self.user.id))

    def test_bad_input(self):
        self.login()
        for body in ({}, {"request_type": "hack"}, {"request_type": ""}):
            self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400, body)
        self.assertEqual(PrivacyRequest.objects.count(), 0)
        self.assertEqual(LegalAuditLog.objects.count(), 0)

    def test_list_is_only_mine(self):
        mine = PrivacyRequest.objects.create(user=self.user, request_type="access")
        PrivacyRequest.objects.create(user=self.other, request_type="access", details="THEIRS")
        self.login()
        r = self.client.get(self.url)
        self.assertEqual([x["id"] for x in r.json()["results"]], [mine.id])
        self.assertNotIn("THEIRS", r.content.decode())

    def test_detail_mine_ok_with_events(self):
        mine = PrivacyRequest.objects.create(user=self.user, request_type="access")
        PrivacyRequestEvent.objects.create(request=mine, event="submitted")
        self.login()
        r = self.client.get(self.detail(mine.id))
        self.assertEqual(r.status_code, 200)
        self.assertEqual([e["event"] for e in r.json()["events"]], ["submitted"])

    def test_detail_of_other_users_request_is_404(self):
        theirs = PrivacyRequest.objects.create(user=self.other, request_type="access", details="THEIRS")
        self.login()
        r = self.client.get(self.detail(theirs.id))
        self.assertEqual(r.status_code, 404)
        self.assertNotIn("THEIRS", r.content.decode())

    def test_detail_no_auth_and_missing(self):
        mine = PrivacyRequest.objects.create(user=self.user, request_type="access")
        self.assertIn(self.client.get(self.detail(mine.id)).status_code, (401, 403))
        self.login()
        self.assertEqual(self.client.get(self.detail(999999)).status_code, 404)

    def test_detail_cannot_be_modified(self):
        mine = PrivacyRequest.objects.create(user=self.user, request_type="access")
        self.login()
        for method in (self.client.put, self.client.patch, self.client.delete):
            self.assertEqual(method(self.detail(mine.id), {"status": "completed"}, format="json").status_code, 405)
        mine.refresh_from_db()
        self.assertEqual(mine.status, "submitted")


class ProcessorsTests(LegalBase):
    def test_public_lists_active_processors(self):
        Processor.objects.create(name="AWS", category="hosting")
        Processor.objects.create(name="Gone", category="email", is_active=False)
        r = self.client.get(BASE + "processors/")
        self.assertEqual(r.status_code, 200)
        rows = r.json()["results"]
        self.assertEqual([p["name"] for p in rows], ["AWS"])
        self.assertEqual(rows[0]["dpa_status"], "requires_review")
