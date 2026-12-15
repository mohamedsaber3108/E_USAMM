"""RQ-095 (P18-S2-T08, T09, T11, T42): primary credential, resolver order, probe, hot rotation.

Fake secrets only. boto3 is mocked. No network.
"""

import json
import os
from unittest import mock

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.admin_ai.models import AIProviderCredential, AITaskRoute
from api.core.models import AdminAuditLog
from services import ai_credentials, ai_probe
from services.ai_service import BedrockClient

User = get_user_model()
KEY_NAMES = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY")
URL = "/api/v1/admin/ai-control/credentials/"


def _secret(tag):
    return json.dumps({"access_key_id": f"fake-id-{tag}", "secret_access_key": f"fake-secret-{tag}"})


def _clean_env(**extra):
    base = {k: v for k, v in os.environ.items() if k not in KEY_NAMES}
    base.update(extra)
    return base


class _Base(TestCase):
    def setUp(self):
        cache.clear()
        p = mock.patch.dict("os.environ", {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()})
        p.start()
        self.addCleanup(p.stop)
        ai_credentials._warned.clear()

    def _cred(self, label, tag, **over):
        c = AIProviderCredential(provider="bedrock", label=label, is_active=True, **over)
        c.set_secret(_secret(tag))
        c.save()
        return c


class ModelTests(_Base):
    def test_second_primary_for_same_provider_is_blocked(self):
        self._cred("a", "a", is_primary=True)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._cred("b", "b", is_primary=True)

    def test_one_primary_per_provider_is_independent(self):
        self._cred("a", "a", is_primary=True)
        other = AIProviderCredential(provider="openai", label="o", is_active=True, is_primary=True)
        other.save()
        self.assertEqual(AIProviderCredential.objects.filter(is_primary=True).count(), 2)

    def test_new_fields_default_off(self):
        c = self._cred("a", "a")
        self.assertFalse(c.is_primary)
        self.assertIsNone(c.rotation_due_at)
        route = AITaskRoute.objects.create(task="t", model_id="m")
        self.assertFalse(route.paused)


@override_settings(AI_VAULT_ENABLED=True)
class ResolverOrderTests(_Base):
    def _picked(self):
        with mock.patch.dict("os.environ", _clean_env(), clear=True):
            return ai_credentials.resolve("bedrock").credential_id

    def test_primary_beats_a_rotated_non_primary(self):
        old_primary = self._cred("p", "p", is_primary=True)
        rotated = self._cred("r", "r1")
        rotated.set_secret(_secret("r2"))
        rotated.save()
        self.assertIsNotNone(rotated.rotated_at)
        self.assertEqual(self._picked(), old_primary.pk)

    def test_never_rotated_primary_beats_rotated_other(self):
        primary = self._cred("p", "p", is_primary=True)  # rotated_at is null
        other = self._cred("o", "o1")
        other.set_secret(_secret("o2"))
        other.save()
        self.assertIsNone(primary.rotated_at)
        self.assertEqual(self._picked(), primary.pk)

    def test_without_primary_most_recently_rotated_wins_and_null_is_last(self):
        # NOTE: SQLite already sorts NULL first on ascending and last on descending, so this
        # does not prove nulls-last ordering on PostgreSQL. It only checks the resolver result here.
        never = self._cred("n", "n")
        rotated = self._cred("r", "r1")
        rotated.set_secret(_secret("r2"))
        rotated.save()
        self.assertEqual(self._picked(), rotated.pk)
        self.assertNotEqual(never.pk, rotated.pk)

    def test_inactive_primary_is_skipped(self):
        primary = self._cred("p", "p", is_primary=True)
        other = self._cred("o", "o")
        AIProviderCredential.objects.filter(pk=primary.pk).update(is_active=False)
        self.assertEqual(self._picked(), other.pk)


class PrimaryEndpointTests(_Base):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)

    def setUp(self):
        super().setUp()
        self.c = APIClient()
        self.c.force_authenticate(self.root)

    def _post(self, pk, client=None, **body):
        body.setdefault("reason", "make primary")
        return (client or self.c).post(f"{URL}{pk}/primary/", body, format="json")

    def test_set_primary_moves_it_and_audits_without_secret(self):
        a = self._cred("a", "a", is_primary=True)
        b = self._cred("b", "b")
        resp = self._post(b.pk)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["is_primary"])
        a.refresh_from_db()
        b.refresh_from_db()
        self.assertFalse(a.is_primary)
        self.assertTrue(b.is_primary)
        row = AdminAuditLog.objects.latest("pk")
        self.assertEqual(row.changes["op"], "set_primary")
        self.assertNotIn("fake-secret", json.dumps(row.changes, default=str))
        self.assertNotIn("fake-secret", resp.content.decode())
        self.assertNotIn("encrypted_secret", resp.content.decode())

    def test_needs_reason_and_active_and_not_already_primary(self):
        a = self._cred("a", "a", is_primary=True)
        b = self._cred("b", "b")
        self.assertEqual(self._post(b.pk, reason="").status_code, 400)
        self.assertEqual(self._post(a.pk).status_code, 409)
        AIProviderCredential.objects.filter(pk=b.pk).update(is_active=False)
        self.assertEqual(self._post(b.pk).status_code, 409)
        self.assertEqual(self._post(99999).status_code, 404)

    def test_non_super_admin_and_anonymous_refused_nothing_changes(self):
        b = self._cred("b", "b")
        for user in (self.staff, None):
            client = APIClient()
            if user:
                client.force_authenticate(user)
            self.assertIn(self._post(b.pk, client).status_code, (401, 403))
        b.refresh_from_db()
        self.assertFalse(b.is_primary)
        self.assertEqual(AdminAuditLog.objects.count(), 0)

    def test_step_up_required_refuses(self):
        b = self._cred("b", "b")
        with mock.patch("api.admin_ai.views_ai_control.step_up_ok", return_value=False):
            self.assertEqual(self._post(b.pk).status_code, 403)
        b.refresh_from_db()
        self.assertFalse(b.is_primary)

    def test_deactivate_clears_primary(self):
        a = self._cred("a", "a", is_primary=True)
        resp = self.c.post(f"{URL}{a.pk}/deactivate/", {"reason": "retire"}, format="json")
        self.assertEqual(resp.status_code, 200)
        a.refresh_from_db()
        self.assertFalse(a.is_primary)
        self.assertFalse(a.is_active)

    def test_rotation_due_at_is_set_on_rotate_and_validated(self):
        a = self._cred("a", "a")
        body = {"reason": "rotate", "secret": json.loads(_secret("a2"))}
        bad = self.c.post(f"{URL}{a.pk}/rotate/", {**body, "rotation_due_at": "soon"}, format="json")
        self.assertEqual(bad.status_code, 400)
        ok = self.c.post(f"{URL}{a.pk}/rotate/", {**body, "rotation_due_at": "2027-03-01T00:00:00Z"}, format="json")
        self.assertEqual(ok.status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.rotation_due_at.year, 2027)
        self.assertEqual(a.version, 2)

    def _rotate(self, pk, **extra):
        body = {"reason": "rotate", "secret": json.loads(_secret("a3")), **extra}
        return self.c.post(f"{URL}{pk}/rotate/", body, format="json")

    def test_rotate_naive_datetime_becomes_aware_utc_not_500(self):
        a = self._cred("a", "a")
        resp = self._rotate(a.pk, rotation_due_at="2027-03-01T10:00:00")
        self.assertEqual(resp.status_code, 200)
        a.refresh_from_db()
        self.assertIsNotNone(a.rotation_due_at.tzinfo)
        self.assertEqual(a.rotation_due_at.utcoffset().total_seconds(), 0)

    def test_rotate_impossible_datetime_is_400_not_500(self):
        a = self._cred("a", "a")
        for bad in ("2027-13-45T99:00:00Z", 12345):
            resp = self._rotate(a.pk, rotation_due_at=bad)
            self.assertEqual(resp.status_code, 400)
            self.assertIn("rotation_due_at", resp.json()["detail"])
        a.refresh_from_db()
        self.assertEqual(a.version, 1)

    def test_rotate_keeps_due_date_when_omitted_and_clears_on_null(self):
        a = self._cred("a", "a")
        self.assertEqual(self._rotate(a.pk, rotation_due_at="2027-03-01T00:00:00Z").status_code, 200)
        self.assertEqual(self._rotate(a.pk).status_code, 200)
        a.refresh_from_db()
        self.assertEqual(a.rotation_due_at.year, 2027)
        self.assertEqual(self._rotate(a.pk, rotation_due_at=None).status_code, 200)
        a.refresh_from_db()
        self.assertIsNone(a.rotation_due_at)

    def test_set_primary_integrity_error_is_409_not_500(self):
        self._cred("a", "a", is_primary=True)
        b = self._cred("b", "b")
        with mock.patch.object(AIProviderCredential, "save", side_effect=IntegrityError("one primary")):
            resp = self._post(b.pk)
        self.assertEqual(resp.status_code, 409)
        b.refresh_from_db()
        self.assertFalse(b.is_primary)


class ProbeUsesResolverTests(_Base):
    @override_settings(AI_VAULT_ENABLED=True)
    def test_vault_only_key_counts_as_configured(self):
        self._cred("a", "a")
        with mock.patch.dict("os.environ", _clean_env(), clear=True), mock.patch("boto3.Session") as sess:
            sess.return_value.get_credentials.return_value = None
            self.assertTrue(ai_probe.ai_configured())

    @override_settings(AI_VAULT_ENABLED=False)
    def test_vault_flag_off_vault_only_key_does_not_count(self):
        self._cred("a", "a")
        with mock.patch.dict("os.environ", _clean_env(), clear=True), mock.patch("boto3.Session") as sess:
            sess.return_value.get_credentials.return_value = None
            self.assertFalse(ai_probe.ai_configured())

    @override_settings(AI_VAULT_ENABLED=False)
    def test_env_keys_still_count(self):
        with mock.patch.dict("os.environ", _clean_env(AWS_ACCESS_KEY_ID="i", AWS_SECRET_ACCESS_KEY="s"), clear=True):
            self.assertTrue(ai_probe.ai_configured())


@override_settings(AI_VAULT_ENABLED=True)
class HotRotationTwoClientsTests(_Base):
    def test_both_clients_rebuild_after_rotation(self):
        cred = self._cred("a", "a1")
        one, two = BedrockClient(), BedrockClient()
        with mock.patch.dict("os.environ", _clean_env(), clear=True):
            with mock.patch("boto3.client") as fake:
                one.client, two.client  # noqa: B018 - first build
                self.assertEqual(fake.call_count, 2)
                one.client, two.client  # noqa: B018 - same version: reused
                self.assertEqual(fake.call_count, 2)
            cred.set_secret(_secret("a2"))
            cred.save()
            with mock.patch("boto3.client") as fake2:
                one.client, two.client  # noqa: B018
                self.assertEqual(fake2.call_count, 2)
                for call in fake2.call_args_list:
                    self.assertEqual(call.kwargs["aws_access_key_id"], "fake-id-a2")
