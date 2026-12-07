"""P18 T12: staff budgets (USD, tokens, calls) and current spend.

- GET  /api/v1/admin/ai-control/budgets/  {results, alerts, scopes}   (ai_control.view_usage)
- POST /api/v1/admin/ai-control/budgets/  create or update one budget  (ai_control.manage)
  body: {scope: "global" or a task key, period: "daily"|"monthly", max_calls, max_tokens, max_usd,
         alert_pct, enabled, reason}. A limit of null means no limit. No budget row means unlimited.

Setting a budget spends nothing. Same permission codes, step-up check and throttle as the rest of
AI Control (_Base). Every change writes one AdminAuditLog row in the same transaction.
"""

from decimal import Decimal, InvalidOperation

from django.db import transaction
from rest_framework.response import Response

from api.core import audit
from services import ai_budget

from .models import AIBudget
from .views_ai_control import _Base, _err

MAX_INT = 10**12
MAX_USD = Decimal("99999999.99")


def _scopes():
    from services.ai_service import TaskType

    return [ai_budget.GLOBAL_SCOPE] + [t.value for t in TaskType]


def _whole(data, key):
    """None for missing or null, else a whole number 0 to MAX_INT. Raises ValueError otherwise."""
    v = data.get(key)
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= MAX_INT:
        raise ValueError(f"{key} must be a whole number of 0 or more, or null.")
    return v


class AIBudgetsView(_Base):
    def get(self, request):
        rows = ai_budget.report()
        alerts = [
            {"scope": r["scope"], "period": r["period"], "state": r["state"], "pct": r["pct"]}
            for r in rows
            if r["state"] in ("alert", "breached")
        ]
        return Response({"results": rows, "alerts": alerts, "scopes": _scopes()})

    def post(self, request):
        bad, reason = self._guard(request)
        if bad:
            return bad
        data = request.data
        scope = data.get("scope")
        if not isinstance(scope, str) or scope not in _scopes():
            return _err('scope must be "global" or a known task.')
        period = data.get("period")
        if period not in (AIBudget.PERIOD_DAILY, AIBudget.PERIOD_MONTHLY):
            return _err('period must be "daily" or "monthly".')
        try:
            max_calls = _whole(data, "max_calls")
            max_tokens = _whole(data, "max_tokens")
        except ValueError as exc:
            return _err(str(exc))
        max_usd = data.get("max_usd")
        if max_usd is not None:
            if isinstance(max_usd, bool) or not isinstance(max_usd, (int, float, str)):
                return _err("max_usd must be a number of 0 or more, or null.")
            try:
                max_usd = Decimal(str(max_usd)).quantize(Decimal("0.01"))
            except InvalidOperation:
                return _err("max_usd must be a number of 0 or more, or null.")
            if not max_usd.is_finite() or not 0 <= max_usd <= MAX_USD:
                return _err("max_usd must be a number of 0 or more, or null.")
        alert_pct = data.get("alert_pct", 80)
        if isinstance(alert_pct, bool) or not isinstance(alert_pct, int) or not 0 <= alert_pct <= 100:
            return _err("alert_pct must be a whole number from 0 to 100.")
        enabled = data.get("enabled", True)
        if not isinstance(enabled, bool):
            return _err("enabled must be true or false.")

        with transaction.atomic():
            budget = AIBudget.objects.select_for_update().filter(scope=scope, period=period).first()
            created = budget is None
            before = None if created else {
                "max_calls": budget.max_calls, "max_tokens": budget.max_tokens,
                "max_usd": str(budget.max_usd) if budget.max_usd is not None else None,
                "alert_pct": budget.alert_pct, "enabled": budget.enabled,
            }
            if created:
                budget = AIBudget(scope=scope, period=period)
            budget.max_calls, budget.max_tokens, budget.max_usd = max_calls, max_tokens, max_usd
            budget.alert_pct, budget.enabled = alert_pct, enabled
            budget.save()
            audit.record(
                request.user,
                "create" if created else "update",
                "AIBudget",
                object_id=budget.pk,
                object_repr=f"{scope} {period}",
                changes={
                    "scope": scope, "period": period, "before": before,
                    "after": {
                        "max_calls": max_calls, "max_tokens": max_tokens,
                        "max_usd": str(max_usd) if max_usd is not None else None,
                        "alert_pct": alert_pct, "enabled": enabled,
                    },
                },
                request=request,
                reason=reason,
            )
        return Response(self._one(budget), status=201 if created else 200)

    @staticmethod
    def _one(budget):
        return next(r for r in ai_budget.report() if r["id"] == budget.pk)
