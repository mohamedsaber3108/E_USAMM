import json
import uuid
from unittest import mock

from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings

from api.admin_ai import agent_plans
from api.admin_ai.models import AgentPlan, AgentToolCall
from services.admin_ai_service import AdminAIService

User = get_user_model()

FAKE_AWS = "AKIAABCDEFGHIJKLMNOP"
FAKE_SK = "sk-fakefakefakefakefakefake1234"
FAKE_SECRET40 = "A" * 40


def _user(name, **kw):
    return User.objects.create_user(email=f"{name}@example.com", password="x-pass-123", **kw)


class PlanModelTests(TestCase):
    def setUp(self):
        self.owner = _user("owner", is_staff=True)
        self.boss = _user("boss", is_staff=True)

    def test_approver_must_differ_from_creator(self):
        p = AgentPlan.objects.create(admin=self.owner)
        with self.assertRaises(ValueError):
            p.advance("approved", approver=self.owner)
        with self.assertRaises(ValueError):
            p.advance("approved")  # no approver
        with self.assertRaises(ValueError):
            p.advance("approved", approver=_user("plain"))  # not staff
        p.refresh_from_db()
        self.assertEqual(p.status, "proposed")
        self.assertIsNone(p.approved_by)
        p.advance("approved", approver=self.boss)
        p.refresh_from_db()
        self.assertEqual(p.status, "approved")
        self.assertEqual(p.approved_by_id, self.boss.pk)

    def test_create_defaults(self):
        p = AgentPlan.objects.create(admin=self.owner, page="courses", steps=[{"a": 1}])
        p.refresh_from_db()
        self.assertEqual(p.status, "proposed")
        self.assertIsInstance(p.id, uuid.UUID)
        self.assertIsNone(p.verified_at)

    def test_status_moves_forward_only(self):
        p = AgentPlan.objects.create(admin=self.owner)
        for nxt in ("approved", "running", "done"):
            p.advance(nxt, approver=self.boss)
            p.refresh_from_db()
            self.assertEqual(p.status, nxt)

    def test_backward_repeat_skip_and_unknown_refused(self):
        p = AgentPlan.objects.create(admin=self.owner)
        with self.assertRaises(ValueError):
            p.advance("running")  # skip approval
        with self.assertRaises(ValueError):
            p.advance("proposed")  # same state
        with self.assertRaises(ValueError):
            p.advance("nonsense")
        with self.assertRaises(ValueError):
            p.advance("")
        p.advance("approved", approver=self.boss)
        with self.assertRaises(ValueError):
            p.advance("approved", approver=self.boss)  # repeat
        p.advance("running")
        with self.assertRaises(ValueError):
            p.advance("proposed")  # backward
        p.refresh_from_db()
        self.assertEqual(p.status, "running")

    def test_final_states_do_not_move(self):
        for final in ("cancelled", "expired"):
            p = AgentPlan.objects.create(admin=self.owner)
            p.advance(final)
            for nxt in ("proposed", "approved", "running", "done", "failed"):
                with self.assertRaises(ValueError):
                    p.advance(nxt)
        p = AgentPlan.objects.create(admin=self.owner, status="running")
        p.advance("failed")
        with self.assertRaises(ValueError):
            p.advance("done")

    def test_running_cannot_be_cancelled(self):
        p = AgentPlan.objects.create(admin=self.owner, status="running")
        with self.assertRaises(ValueError):
            p.advance("cancelled")


class RedactTests(TestCase):
    def test_fake_keys_never_survive(self):
        args = {
            "title": "Intro",
            "api_key": FAKE_SK,
            "aws": {"AWS_SECRET_ACCESS_KEY": FAKE_SECRET40, "id": FAKE_AWS},
            "note": f"use {FAKE_AWS} and {FAKE_SK} and Bearer abc.def.ghi",
            "list": [FAKE_SK, {"Authorization": "Bearer zzz"}],
            "password": "hunter2hunter2",
            "text_pw": "password=hunter2hunter2",
        }
        out = json.dumps(agent_plans.redact(args))
        for bad in (FAKE_AWS, FAKE_SK, FAKE_SECRET40, "hunter2hunter2", "abc.def.ghi", "zzz"):
            self.assertNotIn(bad, out)
        self.assertIn("Intro", out)

    def test_odd_inputs(self):
        self.assertEqual(agent_plans.redact(None), None)
        self.assertEqual(agent_plans.redact(5), 5)
        self.assertEqual(agent_plans.redact([]), [])
        self.assertEqual(agent_plans.redact({}), {})
        self.assertEqual(len(agent_plans.redact("x" * 5000)), 500)
        deep = cur = {}
        for _ in range(20):
            cur["n"] = {}
            cur = cur["n"]
        cur["k"] = FAKE_SK
        self.assertNotIn(FAKE_SK, json.dumps(agent_plans.redact(deep)))
        self.assertNotIn(FAKE_SK, json.dumps(agent_plans.redact({1: object(), "x": FAKE_SK})))


class FlagTests(TestCase):
    def setUp(self):
        self.admin = _user("adm", is_staff=True)
        cache.clear()

    @override_settings(AGENT_PLANS_DB=False)
    def test_flag_off_writes_nothing_cache_still_works(self):
        svc = AdminAIService()
        pid = svc.store_plan(self.admin.pk, "create_course", {"api_key": FAKE_SK}, {"x": 1})
        self.assertEqual(AgentPlan.objects.count(), 0)
        self.assertEqual(svc.get_plan(pid)["action"], "create_course")
        self.assertIsNone(agent_plans.record_plan(self.admin.pk, "a", {}, {}))
        self.assertIsNone(agent_plans.record_tool_call(None, "t", {}))
        self.assertEqual(AgentToolCall.objects.count(), 0)

    def test_flag_default_is_off(self):
        from django.conf import settings

        self.assertFalse(settings.AGENT_PLANS_DB)

    @override_settings(AGENT_PLANS_DB=True)
    def test_flag_on_writes_db_and_cache_with_same_id(self):
        svc = AdminAIService()
        pid = svc.store_plan(
            self.admin.pk, "create_course", {"title": "T", "api_key": FAKE_SK},
            {"assumptions": [f"key {FAKE_AWS}"], "risks": ["r"], "rollback": "undo"},
        )
        self.assertEqual(svc.get_plan(pid)["action"], "create_course")
        plan = AgentPlan.objects.get(pk=pid)
        self.assertEqual(plan.admin_id, self.admin.pk)
        self.assertEqual(plan.status, "proposed")
        self.assertEqual(plan.rollback_note, "undo")
        blob = json.dumps([plan.steps, plan.assumptions, plan.risks])
        self.assertNotIn(FAKE_SK, blob)
        self.assertNotIn(FAKE_AWS, blob)
        self.assertIn('"T"', blob)

    @override_settings(AGENT_PLANS_DB=True)
    def test_flag_on_odd_plan_data_does_not_break_cache_path(self):
        svc = AdminAIService()
        pid = svc.store_plan(self.admin.pk, "x", {}, None)
        self.assertTrue(svc.get_plan(pid))
        self.assertEqual(AgentPlan.objects.filter(pk=pid).count(), 1)
        # DB write fails: cache path still returns an id
        with mock.patch.object(AgentPlan.objects, "create", side_effect=RuntimeError("db down")):
            with self.assertLogs("api.admin_ai.agent_plans", level="WARNING"):
                pid2 = svc.store_plan(self.admin.pk, "x", {}, {})
        self.assertTrue(svc.get_plan(pid2))
        self.assertEqual(AgentPlan.objects.filter(pk=pid2).count(), 0)

    @override_settings(AGENT_PLANS_DB=True)
    def test_tool_call_args_redacted_and_status(self):
        admin = self.admin
        plan = AgentPlan.objects.create(admin=admin, status="approved")
        call = agent_plans.record_tool_call(
            plan, "list_courses", {"api_key": FAKE_SK, "note": FAKE_AWS},
            result_summary=f"ok {FAKE_SK}", ids=[1, 2], actor=admin,
        )
        call.refresh_from_db()
        blob = json.dumps([call.args, call.result_summary, call.ids])
        self.assertNotIn(FAKE_SK, blob)
        self.assertNotIn(FAKE_AWS, blob)
        self.assertEqual(call.status, "ok")
        self.assertEqual(call.ids, [1, 2])
        self.assertEqual(plan.tool_calls.count(), 1)


@override_settings(AGENT_PLANS_DB=True)
class ToolCallRuleTests(TestCase):
    def setUp(self):
        self.admin = _user("tc", is_staff=True)
        self.plan = AgentPlan.objects.create(admin=self.admin)  # proposed

    def test_read_tool_allowed_while_proposed(self):
        call = agent_plans.record_tool_call(self.plan, "list_courses", {}, actor=self.admin)
        self.assertIsNotNone(call)
        self.assertEqual(call.actor_id, self.admin.pk)

    def test_write_tool_refused_while_proposed(self):
        with self.assertLogs("api.admin_ai.agent_plans", level="WARNING"):
            self.assertIsNone(agent_plans.record_tool_call(self.plan, "delete_course", {}, actor=self.admin))
        self.assertEqual(AgentToolCall.objects.count(), 0)

    def test_write_tool_refused_while_approved_and_running_without_a_ready_step(self):
        # I1 fix 8: status alone is not enough; a write needs agent_approval.step_ready (see tests_agent_lifecycle)
        for st in ("approved", "running"):
            self.plan.status = st
            with self.assertLogs("api.admin_ai.agent_plans", level="WARNING"):
                self.assertIsNone(agent_plans.record_tool_call(self.plan, "delete_course", {}, actor=self.admin))
        self.assertEqual(AgentToolCall.objects.count(), 0)

    def test_write_tool_refused_on_final_plan(self):
        self.plan.status = "done"
        with self.assertLogs("api.admin_ai.agent_plans", level="WARNING"):
            self.assertIsNone(agent_plans.record_tool_call(self.plan, "delete_course", {}, actor=self.admin))

    def test_actor_must_be_active_staff(self):
        with self.assertLogs("api.admin_ai.agent_plans", level="WARNING"):
            self.assertIsNone(agent_plans.record_tool_call(self.plan, "list_courses", {}))
            self.assertIsNone(agent_plans.record_tool_call(self.plan, "list_courses", {}, actor=_user("nostaff")))
        self.assertEqual(AgentToolCall.objects.count(), 0)

    def test_big_args_truncated_with_marker(self):
        args = {f"k{i}": "v" * 400 for i in range(60)}  # about 24 KB
        call = agent_plans.record_tool_call(self.plan, "list_courses", args, actor=self.admin)
        call.refresh_from_db()
        self.assertTrue(call.args["_truncated"])
        self.assertGreater(call.args["_original_bytes"], agent_plans.MAX_ARGS_BYTES)
        self.assertLessEqual(len(json.dumps(call.args).encode()), agent_plans.MAX_ARGS_BYTES)

    def test_small_args_kept(self):
        call = agent_plans.record_tool_call(self.plan, "list_courses", {"page": 2}, actor=self.admin)
        self.assertEqual(call.args, {"page": 2})

    def test_ids_capped_with_marker(self):
        n = agent_plans.MAX_IDS
        call = agent_plans.record_tool_call(self.plan, "list_courses", {}, ids=list(range(n + 50)), actor=self.admin)
        call.refresh_from_db()
        self.assertEqual(len(call.ids), n + 1)
        self.assertEqual(call.ids[:n], list(range(n)))
        self.assertIn("truncated 50", call.ids[-1])
        call2 = agent_plans.record_tool_call(self.plan, "list_courses", {}, ids=list(range(n)), actor=self.admin)
        self.assertEqual(len(call2.ids), n)

    def test_db_failure_never_breaks_caller_or_its_transaction(self):
        with mock.patch.object(AgentToolCall.objects, "create", side_effect=RuntimeError("db down")):
            with self.assertLogs("api.admin_ai.agent_plans", level="WARNING"):
                self.assertIsNone(agent_plans.record_tool_call(self.plan, "list_courses", {}, actor=self.admin))
        # a real DB error inside the savepoint leaves the outer transaction usable
        from django.db import IntegrityError

        with mock.patch.object(AgentToolCall.objects, "create", side_effect=IntegrityError("boom")):
            with self.assertLogs("api.admin_ai.agent_plans", level="WARNING"):
                self.assertIsNone(agent_plans.record_tool_call(self.plan, "list_courses", {}, actor=self.admin))
        self.assertIsNotNone(agent_plans.record_tool_call(self.plan, "list_courses", {}, actor=self.admin))

    def test_unserialisable_args_do_not_raise(self):
        call = agent_plans.record_tool_call(self.plan, "list_courses", {"x": object()}, actor=self.admin)
        self.assertIsNotNone(call)


class OwnerReadTests(TestCase):
    def setUp(self):
        self.owner = _user("o1", is_staff=True)
        self.other = _user("o2", is_staff=True)
        self.root = _user("root", is_staff=True, is_superuser=True)
        self.plan = AgentPlan.objects.create(admin=self.owner)

    def test_owner_and_superuser_read(self):
        self.assertEqual(agent_plans.get_plan_for(self.owner, self.plan.id), self.plan)
        self.assertEqual(agent_plans.get_plan_for(self.root, str(self.plan.id)), self.plan)

    def test_other_admin_anonymous_inactive_and_bad_ids_get_none(self):
        from django.contrib.auth.models import AnonymousUser

        self.assertIsNone(agent_plans.get_plan_for(self.other, self.plan.id))
        self.assertIsNone(agent_plans.get_plan_for(AnonymousUser(), self.plan.id))
        self.assertIsNone(agent_plans.get_plan_for(None, self.plan.id))
        self.owner.is_active = False
        self.assertIsNone(agent_plans.get_plan_for(self.owner, self.plan.id))
        self.owner.is_active = True
        self.assertIsNone(agent_plans.get_plan_for(self.owner, uuid.uuid4()))
        self.assertIsNone(agent_plans.get_plan_for(self.owner, "not-a-uuid"))
        self.assertIsNone(agent_plans.get_plan_for(self.owner, ""))


class AdminRegistrationTests(TestCase):
    def test_read_only(self):
        root = _user("r2", is_staff=True, is_superuser=True)
        req = type("R", (), {"user": root})()
        for model in (AgentPlan, AgentToolCall):
            ma = site._registry[model]
            self.assertFalse(ma.has_add_permission(req))
            self.assertFalse(ma.has_change_permission(req))
            self.assertFalse(ma.has_delete_permission(req))
