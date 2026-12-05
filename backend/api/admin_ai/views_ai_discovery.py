"""P18 task 10 (ADR-P18-002): model discovery and route save, Super Admin only.

Kept apart from views_ai_control.py. It reuses that module's base view, so the step-up check,
the write throttle and the permission codes stay in one place (PR 148).

- POST /api/v1/admin/ai-control/credentials/<pk>/discover/  test and discover, cached 5 minutes
- POST /api/v1/admin/ai-control/routes/                     save a task route, models checked
"""

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response

from api.core import audit
from services import ai_model_discovery, ai_providers

from .models import AIProviderCredential, AITaskRoute
from .views_ai_control import _audit, _Base, _err, _present

MAX_FALLBACK = 10
MAX_MODEL_ID = 200


class CredentialDiscoverView(_Base):
    """Calls the provider, caches a good answer for 5 minutes, writes nothing to the credential.

    Only the audit row is written. The model list is returned; the secret never is.
    """

    def post(self, request, pk):
        bad, reason = self._guard(request)
        if bad:
            return bad
        cred = get_object_or_404(AIProviderCredential, pk=pk)
        result = ai_model_discovery.discover_credential(cred, refresh=request.data.get("refresh") is True)
        _audit(request, cred, "discover", reason, status=result.status, count=len(result.models))
        return Response(
            {
                "status": result.status,
                "ok": result.ok,
                "models": result.models,
                "cached": result.cached,
                "message": result.message,
                "credential": _present(cred),
            }
        )


class TaskRouteSaveView(_Base):
    """Create or update the route for one task. The model ids are checked against discovery.

    Refused (422) when discovery worked and an id is not listed. Saved with a warning when
    discovery could not give a list (failed, no key, no list API, empty).
    """

    def post(self, request):
        from services.ai_service import TaskType

        bad, reason = self._guard(request)
        if bad:
            return bad
        data = request.data
        task = data.get("task")
        if not isinstance(task, str) or task not in {t.value for t in TaskType}:
            return _err("task is not known.")
        provider = data.get("provider", "bedrock")
        if not isinstance(provider, str) or not ai_providers.is_known(provider):
            return _err("provider is not known.")
        model_id = data.get("model_id")
        if not isinstance(model_id, str) or not model_id.strip() or len(model_id) > MAX_MODEL_ID:
            return _err(f"model_id is required, {MAX_MODEL_ID} characters or fewer.")
        fallback = data.get("fallback", [])
        if (
            not isinstance(fallback, list)
            or len(fallback) > MAX_FALLBACK
            or not all(isinstance(m, str) and m.strip() and len(m) <= MAX_MODEL_ID for m in fallback)
        ):
            return _err(f"fallback must be a list of up to {MAX_FALLBACK} model ids.")
        enabled = data.get("enabled", True)
        if not isinstance(enabled, bool):
            return _err("enabled must be true or false.")
        model_id = model_id.strip()
        fallback = [m.strip() for m in fallback]

        verdict, unlisted, message = ai_model_discovery.check_route_models(provider, [model_id, *fallback])
        if verdict == "refuse":
            return Response({"detail": message, "unlisted": unlisted}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

        with transaction.atomic():
            route = AITaskRoute.objects.select_for_update().filter(task=task).first()
            created = route is None
            if created:
                route = AITaskRoute(task=task)
            route.provider, route.model_id, route.fallback = provider, model_id, fallback
            route.enabled, route.updated_by = enabled, request.user
            route.save()
            audit.record(
                request.user,
                "create" if created else "update",
                "AITaskRoute",
                object_id=route.pk,
                object_repr=repr(route),
                changes={
                    "task": task,
                    "provider": provider,
                    "model_id": model_id,
                    "fallback": fallback,
                    "enabled": enabled,
                    "check": verdict,
                },
                request=request,
                reason=reason,
            )
        return Response(
            {
                "id": route.pk,
                "task": route.task,
                "provider": route.provider,
                "model_id": route.model_id,
                "fallback": route.fallback,
                "enabled": route.enabled,
                "warning": message if verdict == "warn" else None,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
