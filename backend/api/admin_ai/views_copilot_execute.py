"""P26 copilot execute v2 endpoints (api/v1/admin/copilot/...). The admin page is /admin/copilot (frontend AdminCopilot.tsx).

All answer 404 while ADMIN_COPILOT_WRITE_ENABLED is off (after the permission check, so a
learner still gets 403 and an anonymous caller 401, as on every other admin route).
  GET  copilot/plans/                                  your plans, and open plans of others for an approver
  POST copilot/plans/                                  propose (needs ai_agent.plan)
  POST copilot/plans/<id>/approve/                     another staff member approves the plan (ai_agent.approve)
  POST copilot/plans/<id>/steps/<i>/approve/           the same person approves one step
  POST copilot/plans/<id>/steps/<i>/run/               the requester runs the approved step once
Approve calls must send the plan_hash they read. The server issues the plan id and the hash;
a changed plan has a new hash, so an old confirmation cannot be reused.
"""
from django.db.models import Q
from django.http import Http404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.permission_classes import HasPermission

from . import agent_approval, agent_executors, agent_plans
from .models import AgentPlan


class _Gate(HasPermission):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if not agent_plans.lifecycle_enabled():
            raise Http404()
        return True


CanPlan = _Gate.for_code("ai_agent.plan")
CanApprove = _Gate.for_code("ai_agent.approve")


def _lang(request):
    return "ar" if str(request.headers.get("Accept-Language", "")).lower().startswith("ar") else "en"


def _refused(exc, request, code=status.HTTP_400_BAD_REQUEST):
    lang = _lang(request)
    return Response({"detail": exc.ar if lang == "ar" else exc.en, "code": exc.key}, status=code)


def _plan_json(plan):
    return {"id": str(plan.pk), "status": plan.status, "plan_hash": plan.plan_hash, "steps": plan.steps,
            "autonomy": plan.autonomy, "expires_at": plan.expires_at, "approved_by": plan.approved_by_id}


def _plan_or_404(plan_id):
    plan = AgentPlan.objects.filter(pk=plan_id).first() if _valid_uuid(plan_id) else None
    if plan is None:
        raise Http404()
    return plan


def _valid_uuid(value):
    import uuid

    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False


def _hash_ok(plan, request):
    return request.data.get("plan_hash") == plan.plan_hash


def _listed_json(plan, user):
    row = _plan_json(plan)
    row.update({
        "mine": plan.admin_id == user.pk,
        "admin_email": plan.admin.email,
        "approved_steps": sorted({a.step_index for a in plan.step_approvals.all() if a.voided_at is None}),
        "calls": [{"tool": c.tool, "status": c.status, "result": c.result_summary} for c in plan.tool_calls.all()],
    })
    return row


class CopilotPlanView(APIView):
    permission_classes = [CanPlan]

    def get_permissions(self):
        return [(CanPlan | CanApprove)()] if self.request.method == "GET" else super().get_permissions()

    def get(self, request):
        """The last 50 plans of this page: your own, plus (for an approver) other people's open plans."""
        user = request.user
        qs = AgentPlan.objects.filter(autonomy=AgentPlan.AUTONOMY_STEP_APPROVAL).select_related("admin")
        if not CanApprove().has_permission(request, self):
            qs = qs.filter(admin=user)
        else:
            open_states = [AgentPlan.STATUS_PROPOSED, AgentPlan.STATUS_APPROVED, AgentPlan.STATUS_RUNNING]
            qs = qs.filter(Q(admin=user) | Q(status__in=open_states))
        plans = qs.prefetch_related("step_approvals", "tool_calls").order_by("-created_at")[:50]
        return Response({"results": [_listed_json(p, user) for p in plans]})

    def post(self, request):
        steps = request.data.get("steps")
        try:
            agent_executors.check_steps(steps)
            plan = agent_plans.create_lifecycle_plan(
                request.user, steps, autonomy=AgentPlan.AUTONOMY_STEP_APPROVAL,
                page=str(request.data.get("page") or "copilot"), request=request)
        except agent_plans.PlanRefused as exc:
            return _refused(exc, request)
        return Response(_plan_json(plan), status=status.HTTP_201_CREATED)


class CopilotPlanApproveView(APIView):
    permission_classes = [CanApprove]

    def post(self, request, plan_id):
        plan = _plan_or_404(plan_id)
        if not _hash_ok(plan, request):
            return _refused(agent_plans.PlanRefused("hash_mismatch"), request, status.HTTP_409_CONFLICT)
        try:
            plan = agent_approval.approve_plan(plan, request.user, request)
        except agent_plans.PlanRefused as exc:
            return _refused(exc, request, status.HTTP_403_FORBIDDEN)
        return Response(_plan_json(plan))


class CopilotStepApproveView(APIView):
    permission_classes = [CanApprove]

    def post(self, request, plan_id, step):
        plan = _plan_or_404(plan_id)
        if not _hash_ok(plan, request):
            return _refused(agent_plans.PlanRefused("hash_mismatch"), request, status.HTTP_409_CONFLICT)
        try:
            row = agent_approval.approve_step(plan, step, request.user, request)
        except agent_plans.PlanRefused as exc:
            return _refused(exc, request, status.HTTP_403_FORBIDDEN)
        return Response({"plan": str(plan.pk), "step": row.step_index, "approved_by": row.approver_id})


class CopilotStepRunView(APIView):
    permission_classes = [CanPlan]

    def post(self, request, plan_id, step):
        plan = agent_plans.get_plan_for(request.user, plan_id) if _valid_uuid(plan_id) else None
        if plan is None:
            raise Http404()
        try:
            call, failure = agent_executors.run_step(plan, step, request.user, request)
        except agent_plans.PlanRefused as exc:
            return _refused(exc, request, status.HTTP_403_FORBIDDEN)
        if failure is not None:
            return _refused(failure, request, status.HTTP_422_UNPROCESSABLE_ENTITY)
        return Response({"plan": str(plan.pk), "step": step, "tool": call.tool, "status": call.status,
                         "result": call.result_summary, "ids": call.ids})
