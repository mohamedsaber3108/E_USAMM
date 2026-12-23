"""P26 copilot execute v2: executors that really change data, and the run gate in front of them.

Flow (all behind ADMIN_COPILOT_WRITE_ENABLED, default off):
  1. propose  : agent_plans.create_lifecycle_plan (server stores the steps and the plan hash).
  2. approve  : a DIFFERENT staff member approves the plan and then each step (agent_approval).
                The approval is issued and stored by the server and is bound to the plan hash,
                so changed arguments need a new approval. The caller never sends "confirmed".
  3. run      : run_step re-checks everything from the database (agent_approval.step_check),
                runs one allow-listed executor once, writes an AgentToolCall and an audit row.

Allow-list: publish_course, unpublish_course, send_notification, add_course_to_bundle.
Anything else is refused. Names that look like secrets, settings, deletes, refunds or role and
permission changes are denied by name first (DENY_WORDS), so a later registry change cannot open them.
"""
import logging

from django.db import transaction
from django.utils import timezone
from django.utils.html import escape

from services.log_scrub import scrub

from . import agent_approval
from .agent_plans import PlanRefused, _audit
from .models import AgentPlan, AgentToolCall

logger = logging.getLogger(__name__)

# A tool whose name holds one of these is never run, whatever the registry says.
DENY_WORDS = ("delete", "remove", "destroy", "drop", "purge", "wipe", "refund", "role", "permission", "grant",
              "secret", "key", "credential", "password", "token", "setting", "config", "env")


class StepBlocked(PlanRefused):
    """step_check said no. .key is the b_* message key."""


def denied(tool):
    name = str(tool or "").lower()
    return any(w in name for w in DENY_WORDS)


def _int(params, name):
    value = params.get(name)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise PlanRefused("bad_params", field=name)
    return value


def _course(params):
    from api.courses.models import Course

    cid = _int(params, "course_id")
    course = Course.objects.filter(pk=cid).first()
    if course is None:
        raise PlanRefused("no_target", field="course_id")
    return course


def _text(params, name, limit):
    value = params.get(name)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise PlanRefused("bad_params", field=name)
    return value.strip()


def check_publish_course(params):
    return {"course_id": _course(params).pk}


def check_unpublish_course(params):
    return {"course_id": _course(params).pk}


def check_send_notification(params):
    from django.contrib.auth import get_user_model

    uid = _int(params, "user_id")
    if not get_user_model().objects.filter(pk=uid, is_active=True).exists():
        raise PlanRefused("no_target", field="user_id")
    return {"user_id": uid, "subject": _text(params, "subject", 200), "body": _text(params, "body", 2000)}


def check_add_course_to_bundle(params):
    from api.courses.models import CourseBundle

    bid = _int(params, "bundle_id")
    if not CourseBundle.objects.filter(pk=bid, is_official=True).exists():  # a learner's own bundle is never touched
        raise PlanRefused("no_target", field="bundle_id")
    return {"bundle_id": bid, "course_id": _course(params).pk}


def run_publish_course(params, actor):
    """Same gate and fields as the Django admin action Publish selected courses."""
    from services.quality_assurance_service import PublishBlocked, ensure_publishable

    course = _course(params)
    try:
        ensure_publishable(course)
    except PublishBlocked as blocked:
        raise PlanRefused("exec_blocked", why="; ".join(map(str, blocked.blocking_issues))[:300])
    course.status = "published"
    course.published_at = timezone.now()
    course.save(update_fields=["status", "published_at"])
    return f"course {course.pk} published", [course.pk]


def run_unpublish_course(params, actor):
    """Same change as the Django admin action Unpublish selected courses (back to draft)."""
    course = _course(params)
    course.status = "draft"
    course.save(update_fields=["status"])
    return f"course {course.pk} unpublished", [course.pk]


def run_send_notification(params, actor):
    """One mail through the outbox. The outbox mode (draft by default) and the send blocks still decide
    whether it leaves the building: this never calls the mail backend itself."""
    from django.contrib.auth import get_user_model

    from api.notifications import outbox

    user = get_user_model().objects.get(pk=params["user_id"])
    row = outbox.enqueue(user, "copilot_notice", params["subject"], f"<p>{escape(params['body'])}</p>",
                         text_content=params["body"], requested_by=actor)
    if row is None:
        raise PlanRefused("exec_blocked", why="mail sending is off")
    return f"outbox mail {row.pk} {row.status}", [row.pk]


def run_add_course_to_bundle(params, actor):
    from api.courses.models import CourseBundle

    bundle = CourseBundle.objects.get(pk=params["bundle_id"], is_official=True)
    course = _course(params)
    bundle.courses.add(course)
    return f"course {course.pk} added to bundle {bundle.pk}", [bundle.pk, course.pk]


# tool -> (check params, run). The permission code and risk come from agent_plans.STEP_TOOLS.
EXECUTORS = {
    "publish_course": (check_publish_course, run_publish_course),
    "unpublish_course": (check_unpublish_course, run_unpublish_course),
    "send_notification": (check_send_notification, run_send_notification),
    "add_course_to_bundle": (check_add_course_to_bundle, run_add_course_to_bundle),
}


def check_steps(steps):
    """Refuse a proposal that holds any tool outside the allow-list or any bad argument."""
    if not isinstance(steps, (list, tuple)):
        raise PlanRefused("need_step")
    for i, s in enumerate(steps):
        tool = str((s or {}).get("tool") if isinstance(s, dict) else "")
        if denied(tool) or tool not in EXECUTORS:
            raise PlanRefused("tool_unknown", i=i, tool=tool[:40])
        EXECUTORS[tool][0]((s.get("params") or {}) if isinstance(s.get("params") or {}, dict) else {})


def _already_ran(plan, step_index):
    return any(c.ids == [step_index] for c in plan.tool_calls.exclude(status=AgentToolCall.STATUS_PENDING))


def run_step(plan, step_index, user, request=None):
    """Run one approved step once. Returns the AgentToolCall. Raises PlanRefused (or StepBlocked)."""
    from api.core.permission_catalogue import has_catalogue_permission

    if not agent_approval.lifecycle_enabled():
        raise StepBlocked("b_off")
    with transaction.atomic():
        plan = AgentPlan.objects.select_for_update().get(pk=plan.pk)
        if user.pk != plan.admin_id:
            raise PlanRefused("only_requester")
        ok, key = agent_approval.step_check(plan, step_index)
        if not ok:
            raise StepBlocked(key)
        plan.refresh_from_db()
        step = plan.steps[step_index]
        tool = step.get("tool")
        if denied(tool) or tool not in EXECUTORS:
            raise PlanRefused("tool_unknown", i=step_index, tool=str(tool)[:40])
        if not has_catalogue_permission(user, step["permission"]):
            raise PlanRefused("requester_lacks", codes=step["permission"])
        approval = plan.step_approvals.filter(step_index=step_index, voided_at__isnull=True,
                                              plan_hash=plan.plan_hash).first()
        if approval is None:  # these tools always need their own step approval, whatever the autonomy level
            raise StepBlocked("b_step_not_approved")
        if _already_ran(plan, step_index):
            raise PlanRefused("already_run")
        check, run = EXECUTORS[tool]
        params = check(step.get("params") or {})
        if plan.status == AgentPlan.STATUS_APPROVED:
            plan.advance(AgentPlan.STATUS_RUNNING)
        try:
            with transaction.atomic():
                summary, ids = run(params, user)
        except PlanRefused as exc:
            _finish(plan, step_index, tool, params, user, exc.en, [], AgentToolCall.STATUS_FAILED, request)
            return None, exc
        call = _finish(plan, step_index, tool, params, user, summary, ids, AgentToolCall.STATUS_OK, request)
    return call, None


def _finish(plan, step_index, tool, params, user, summary, ids, status, request):
    from .agent_plans import redact

    call = AgentToolCall.objects.create(plan=plan, actor=user, tool=tool, args=redact(params),
                                        result_summary=scrub(str(summary))[:500], ids=[step_index], status=status)
    _audit(user, "agent_step_run" if status == AgentToolCall.STATUS_OK else "agent_step_run_failed", plan, request,
           step=step_index, tool=tool, targets=ids, plan_hash=plan.plan_hash, result=scrub(str(summary))[:200])
    if status == AgentToolCall.STATUS_FAILED:
        plan.advance(AgentPlan.STATUS_FAILED)
    elif len({c.ids[0] for c in plan.tool_calls.filter(status=AgentToolCall.STATUS_OK)}) >= len(plan.steps):
        plan.advance(AgentPlan.STATUS_DONE)
    return call
