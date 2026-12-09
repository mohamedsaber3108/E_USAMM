"""P18 task 10 (ADR-P18-002): model discovery, route save check, runtime order.

Fake secrets and fake model ids. The provider adapters are patched; the network is blocked.
"""

import os
from unittest import mock

from cryptography.fernet import Fernet
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.admin_ai.models import AIProviderCredential, AITaskRoute
from api.core.models import AdminAuditLog
from services import ai_model_discovery as disc
from services.ai_service import ModelRouter, TaskType

User = get_user_model()
BASE = "/api/v1/admin/ai-control/"
FAKE_KEY = "FAKE-api-key-0123456789-abcdef"
LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


def _no_network(*a, **k):
    raise AssertionError("network used")


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)

    def setUp(self):
        ModelRouter.invalidate_route_cache()  # T11: the route cache must not leak between tests
        self.addCleanup(ModelRouter.invalidate_route_cache)
        p = override_settings(CACHES=LOCMEM)
        p.enable()
        self.addCleanup(p.disable)
        cache.clear()
        p = mock.patch.dict(os.environ, {"AI_CREDENTIALS_MASTER_KEY": Fernet.generate_key().decode()})
        p.start()
        self.addCleanup(p.stop)
        for target in ("socket.socket.connect", "socket.create_connection", "socket.getaddrinfo"):
            q = mock.patch(target, side_effect=_no_network)
            q.start()
            self.addCleanup(q.stop)
        self.c = APIClient()
        self.c.force_authenticate(self.root)

    def make_cred(self, provider="openai", label="main", secret=None, **over):
        over.setdefault("is_active", True)
        cred = AIProviderCredential(provider=provider, label=label, **over)
        cred.set_secret(secret or {"api_key": FAKE_KEY})
        cred.save()
        return cred

    def fetcher(self, provider="openai", result=None, exc=None):
        m = mock.Mock(side_effect=exc) if exc else mock.Mock(return_value=result)
        p = mock.patch.dict(disc._FETCHERS, {provider: m})
        p.start()
        self.addCleanup(p.stop)
        return m


@override_settings(AI_VAULT_ENABLED=True)
class DiscoverEndpointTests(Base):
    def post(self, cred, **over):
        body = {"reason": "check models"}
        body.update(over)
        return self.c.post(f"{BASE}credentials/{cred.pk}/discover/", body, format="json")

    def test_success_lists_models_audits_and_writes_nothing_else(self):
        cred = self.make_cred()
        self.fetcher(result=["m-b", "m-a", "m-a"])
        resp = self.post(cred)
        self.assertEqual(resp.status_code, 200, resp.content)
        body = resp.json()
        self.assertEqual((body["status"], body["ok"], body["cached"]), ("ok", True, False))
        self.assertEqual(body["models"], ["m-a", "m-b"])
        self.assertNotIn(FAKE_KEY, resp.content.decode())
        cred.refresh_from_db()
        self.assertIsNotNone(cred.last_tested_at)  # P18-S2-T13: a live discover counts as a test
        self.assertTrue(cred.last_test_ok)
        self.assertEqual(cred.version, 1)
        row = AdminAuditLog.objects.get()
        self.assertEqual(row.changes["op"], "discover")
        self.assertEqual(row.changes["count"], 2)
        self.assertEqual(row.reason, "check models")
        self.assertNotIn(FAKE_KEY, str(row.changes))
        self.assertEqual(AITaskRoute.objects.count(), 0)

    def test_cache_hit_then_refresh(self):
        cred = self.make_cred()
        f = self.fetcher(result=["m-a"])
        self.assertFalse(self.post(cred).json()["cached"])
        second = self.post(cred).json()
        self.assertTrue(second["cached"])
        self.assertEqual(second["models"], ["m-a"])
        self.assertEqual(f.call_count, 1)
        self.assertFalse(self.post(cred, refresh=True).json()["cached"])
        self.assertEqual(f.call_count, 2)

    def test_provider_error_has_no_cause_text_and_is_not_cached(self):
        cred = self.make_cred()
        f = self.fetcher(exc=RuntimeError(f"boom {FAKE_KEY}"))
        body = self.post(cred).json()
        self.assertEqual((body["status"], body["ok"], body["models"]), ("error", False, []))
        self.assertNotIn(FAKE_KEY, str(body))
        self.assertNotIn("boom", str(body))
        self.post(cred)
        self.assertEqual(f.call_count, 2)

    def test_no_key_inactive_or_unreadable(self):
        f = self.fetcher(result=["m-a"])
        inactive = self.make_cred(is_active=False)
        self.assertEqual(self.post(inactive).json()["status"], "no_key")
        empty = AIProviderCredential.objects.create(provider="openai", label="empty")
        self.assertEqual(self.post(empty).json()["status"], "no_key")
        self.assertEqual(f.call_count, 0)

    def test_provider_without_list_api_is_unsupported(self):
        cred = self.make_cred(
            provider="azure_openai",
            secret={"api_key": FAKE_KEY, "endpoint": "https://x.openai.azure.com", "deployment": "d"},
        )
        body = self.post(cred).json()
        self.assertEqual(body["status"], "unsupported")
        self.assertFalse(body["ok"])

    def test_empty_list_is_unknown_not_ok(self):
        cred = self.make_cred()
        f = self.fetcher(result=[])
        self.assertEqual(self.post(cred).json()["status"], "empty")
        self.post(cred)
        self.assertEqual(f.call_count, 2)  # empty is not cached

    def test_unknown_provider_function(self):
        self.assertEqual(disc.discover_for_provider("nope").status, "unsupported")
        self.assertEqual(disc.check_route_models("nope", ["m"])[0], "warn")

    def test_openai_compatible_private_host_is_refused_before_any_request(self):
        cred = self.make_cred(
            provider="openai_compatible", secret={"api_key": FAKE_KEY, "base_url": "https://llm.example.com/v1"}
        )
        with mock.patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("10.0.0.5", 443))]):
            with mock.patch.object(disc, "_PinnedHTTPSConnection") as conn:
                body = self.post(cred).json()
        self.assertEqual(body["status"], "error")
        conn.assert_not_called()

    def test_reason_required_and_superuser_only(self):
        cred = self.make_cred()
        f = self.fetcher(result=["m-a"])
        self.assertEqual(self.post(cred, reason="").status_code, 400)
        for user in (self.staff, None):
            c = APIClient()
            if user:
                c.force_authenticate(user)
            r = c.post(f"{BASE}credentials/{cred.pk}/discover/", {"reason": "x"}, format="json")
            self.assertIn(r.status_code, (401, 403))
        self.assertEqual(self.c.post(f"{BASE}credentials/9999/discover/", {"reason": "x"}, format="json").status_code, 404)
        self.assertEqual(f.call_count, 0)
        self.assertEqual(AdminAuditLog.objects.count(), 0)


class RouteSaveTests(Base):
    def save(self, **over):
        body = {"task": TaskType.LEARNING_COACH.value, "provider": "bedrock", "model_id": "m-a", "reason": "set"}
        body.update(over)
        return self.c.post(f"{BASE}routes/", body, format="json")

    def listed(self, *ids):
        p = mock.patch.object(disc, "discover_for_provider", return_value=disc.Result("ok", list(ids)))
        p.start()
        self.addCleanup(p.stop)

    def test_accept_listed_model_and_fallback(self):
        self.listed("m-a", "m-b")
        resp = self.save(fallback=["m-b"])
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertIsNone(resp.json()["warning"])
        route = AITaskRoute.objects.get()
        self.assertEqual((route.model_id, route.fallback, route.updated_by_id), ("m-a", ["m-b"], self.root.pk))
        row = AdminAuditLog.objects.get()
        self.assertEqual(row.changes["check"], "ok")

    def test_refuse_unlisted_model(self):
        self.listed("m-b")
        resp = self.save()
        self.assertEqual(resp.status_code, 422)
        self.assertEqual(resp.json()["unlisted"], ["m-a"])
        self.assertEqual(AITaskRoute.objects.count(), 0)
        self.assertEqual(AdminAuditLog.objects.count(), 0)

    def test_refuse_unlisted_fallback(self):
        self.listed("m-a")
        resp = self.save(fallback=["m-a", "m-zzz"])
        self.assertEqual(resp.status_code, 422)
        self.assertEqual(resp.json()["unlisted"], ["m-zzz"])

    def test_warn_and_save_when_discovery_gave_no_list(self):
        for status in ("error", "no_key", "unsupported", "empty"):
            with mock.patch.object(disc, "discover_for_provider", return_value=disc.Result(status, message="x")):
                resp = self.save(model_id=f"m-{status}")
            self.assertEqual(resp.status_code, 200 if status != "error" else 201, resp.content)
            self.assertIn("could not be checked", resp.json()["warning"])
        self.assertEqual(AITaskRoute.objects.get().model_id, "m-empty")  # one row per task, updated
        self.assertEqual(AdminAuditLog.objects.filter(changes__check="warn").count(), 4)

    def test_warn_when_provider_has_no_key_end_to_end(self):
        resp = self.save(provider="openai")  # no credential at all, vault flag off
        self.assertEqual(resp.status_code, 201)
        self.assertIn("could not be checked", resp.json()["warning"])

    @override_settings(AI_VAULT_ENABLED=True)
    def test_end_to_end_with_vault_credential_and_cache(self):
        self.make_cred(
            provider="bedrock", secret={"access_key_id": "FAKEAKID", "secret_access_key": "FAKESECRET"}, region="r-1"
        )
        f = self.fetcher("bedrock", ["us.m-a:0", "m-b"])
        self.assertEqual(self.save(model_id="m-a").status_code, 201)  # region prefix and version are ignored
        self.assertEqual(self.save(model_id="m-nope").status_code, 422)
        self.assertEqual(f.call_count, 1)  # second check served from the 5 minute cache

    def test_update_existing_route(self):
        self.listed("m-a", "m-b")
        self.assertEqual(self.save().status_code, 201)
        resp = self.save(model_id="m-b", enabled=False)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(AITaskRoute.objects.count(), 1)
        self.assertFalse(AITaskRoute.objects.get().enabled)
        self.assertEqual(AdminAuditLog.objects.count(), 2)

    def test_bad_input_and_permissions(self):
        self.listed("m-a")
        bad = (
            {"task": "nope"},
            {"task": None},
            {"provider": "nope"},
            {"model_id": ""},
            {"model_id": None},
            {"model_id": "x" * 201},
            {"fallback": "m-a"},
            {"fallback": [1]},
            {"fallback": ["m-a"] * 11},
            {"enabled": "yes"},
            {"reason": ""},
        )
        for over in bad:
            self.assertEqual(self.save(**over).status_code, 400, over)
        self.assertEqual(AITaskRoute.objects.count(), 0)
        c = APIClient()
        c.force_authenticate(self.staff)
        r = c.post(f"{BASE}routes/", {"task": "learning_coach", "model_id": "m-a", "reason": "x"}, format="json")
        self.assertEqual(r.status_code, 403)


class RuntimeOrderTests(Base):
    task = TaskType.LEARNING_COACH

    def route(self, **over):
        vals = {"task": self.task.value, "provider": "bedrock", "model_id": "route-1", "fallback": ["route-2"]}
        vals.update(over)
        return AITaskRoute.objects.create(**vals)

    def ids(self, task=None):
        return [c.model_id for c in ModelRouter.get_fallback_chain(task or self.task)]

    def test_no_route_means_code_chain_unchanged(self):
        code = [c.model_id for c in ModelRouter.FALLBACK_CHAINS[self.task]]
        self.assertEqual(self.ids(), code)
        self.assertEqual(ModelRouter.get_model_for_task(self.task).model_id, code[0])

    def test_enabled_route_first_then_code_chain(self):
        code = [c.model_id for c in ModelRouter.FALLBACK_CHAINS[self.task]]
        self.route()
        self.assertEqual(self.ids(), ["route-1", "route-2", *code])
        self.assertEqual(ModelRouter.get_model_for_task(self.task).model_id, "route-1")

    def test_route_model_that_is_in_code_chain_is_not_repeated_and_keeps_its_config(self):
        first = ModelRouter.FALLBACK_CHAINS[self.task][0]
        self.route(model_id=first.model_id, fallback=[])
        chain = ModelRouter.get_fallback_chain(self.task)
        self.assertEqual([c.model_id for c in chain].count(first.model_id), 1)
        self.assertIs(chain[0], first)

    def test_disabled_or_non_bedrock_route_is_ignored(self):
        code = [c.model_id for c in ModelRouter.FALLBACK_CHAINS[self.task]]
        row = self.route(enabled=False)
        self.assertEqual(self.ids(), code)
        row.delete()
        self.route(provider="openai")
        self.assertEqual(self.ids(), code)

    def test_other_task_not_affected(self):
        self.route()
        other = TaskType.COURSE_GENERATION
        self.assertEqual(self.ids(other), [c.model_id for c in ModelRouter.FALLBACK_CHAINS[other]])

    def test_default_model_when_no_code_chain(self):
        with mock.patch.dict(ModelRouter.FALLBACK_CHAINS):
            del ModelRouter.FALLBACK_CHAINS[self.task]
            self.assertEqual(self.ids(), [ModelRouter.DEFAULT_MODEL.model_id])
            self.route()
            self.assertEqual(self.ids(), ["route-1", "route-2", ModelRouter.DEFAULT_MODEL.model_id])

    def test_database_error_falls_back_to_code_chain(self):
        code = [c.model_id for c in ModelRouter.FALLBACK_CHAINS[self.task]]
        self.route()
        with mock.patch.object(AITaskRoute.objects, "filter", side_effect=RuntimeError("db down")):
            self.assertEqual(self.ids(), code)
            self.assertEqual(ModelRouter.get_model_for_task(self.task).model_id, code[0])

    def test_discovery_is_never_called_at_runtime(self):
        self.route()
        with mock.patch.object(disc, "discover_for_provider", side_effect=AssertionError("called")):
            with mock.patch.object(disc, "discover_credential", side_effect=AssertionError("called")):
                self.ids()
                ModelRouter.get_model_for_task(self.task)

    def test_route_with_junk_fallback_entries(self):
        self.route(fallback=[None, 5, "route-2"])
        self.assertEqual(self.ids()[:2], ["route-1", "route-2"])
