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
from django.utils import timezone
from rest_framework import status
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


# ---- AI cost control: limits, feature groups, pause-all, FX setting -----------------------------
#
# GET  ai-control/limits/                  {results, needs_global_cap, system_floor, paused, show_egp, groups}
# POST ai-control/limits/                  create one limit
# PATCH/DELETE ai-control/limits/<id>/     change or remove one limit
# POST ai-control/limits/user-overrides/   same override for many users (list of user ids)
# GET/POST ai-control/feature-groups/ and PATCH/DELETE ai-control/feature-groups/<id>/
# GET/POST ai-control/pause/               pause-all switch
# GET/POST ai-control/fx/                  show_egp setting
# Every write: Super Admin (ai_control.manage), recent MFA, a reason, one audit row, cache flush.

MAX_BULK_USERS = 200
MAX_AMOUNT = Decimal("1000000000000")


def _flush():
    from services import ai_limits

    ai_limits.flush()


def _group_keys():
    from services import ai_limits

    from .models import AIFeatureGroup

    return set(AIFeatureGroup.objects.values_list("key", flat=True)) | {ai_limits.OTHER}


def _limit_json(x):
    return {
        "id": x.pk, "level": x.level, "target": x.target, "feature_group": x.feature_group, "metric": x.metric,
        "amount": str(x.amount.normalize() if x.amount == x.amount.to_integral() else x.amount),
        "period": x.period, "period_start": x.period_start, "period_end": x.period_end,
        "thresholds": x.thresholds, "action_at_100": x.action_at_100, "active_from": x.active_from,
        "active_to": x.active_to, "override_type": x.override_type, "enabled": x.enabled,
        "updated_at": x.updated_at,
    }


def _group_json(g):
    return {
        "id": g.pk, "key": g.key, "name_en": g.name_en, "name_ar": g.name_ar, "patterns": g.patterns,
        "enabled": g.enabled, "sort_order": g.sort_order,
    }


def _dt(data, key):
    from django.utils.dateparse import parse_datetime

    v = data.get(key)
    if v in (None, ""):
        return None
    d = parse_datetime(v) if isinstance(v, str) else None
    if d is None:
        raise ValueError(f"{key} must be an ISO date and time or null.")
    from datetime import timezone as dt_tz

    return d if d.tzinfo else d.replace(tzinfo=dt_tz.utc)


def _clean_limit(data, base, user_model_cls, creating=False):
    """Validated field dict for an AILimit from request data over a base dict. Raises ValueError.

    creating=True: nothing is pre-filled. period and thresholds must be sent (owner rule). A block or
    unlimited user override has a fixed period (day) and no alert thresholds, so it needs neither.
    """
    from .models import AILimit

    f = dict(base)
    if creating:
        if data.get("override_type") in ("block", "unlimited"):
            f["period"], f["thresholds"] = f.get("period") or "day", []
        else:
            for k in ("period", "thresholds"):
                if k not in data:
                    raise ValueError(f"{k} is required. Nothing is pre-filled, send it.")
    for k in ("level", "target", "feature_group", "metric", "period", "action_at_100", "override_type"):
        if k in data:
            if not isinstance(data[k], str):
                raise ValueError(f"{k} must be text.")
            f[k] = data[k]
    if "enabled" in data:
        if not isinstance(data["enabled"], bool):
            raise ValueError("enabled must be true or false.")
        f["enabled"] = data["enabled"]
    for k in ("period_start", "period_end", "active_from", "active_to"):
        if k in data:
            f[k] = _dt(data, k)
    if "amount" in data:
        a = data["amount"]
        if isinstance(a, bool) or not isinstance(a, (int, float, str)):
            raise ValueError("amount must be a number of 0 or more.")
        try:
            f["amount"] = Decimal(str(a))
        except InvalidOperation:
            raise ValueError("amount must be a number of 0 or more.")
    if "thresholds" in data:
        t = data["thresholds"]
        if (
            not isinstance(t, list) or len(t) > 10
            or any(isinstance(i, bool) or not isinstance(i, int) or not 1 <= i <= 100 for i in t)
        ):
            raise ValueError("thresholds must be a list of up to 10 whole percentages from 1 to 100.")
        f["thresholds"] = sorted(set(t))

    level = f.get("level")
    if level not in {c for c, _ in AILimit.LEVELS}:
        raise ValueError("level is not known.")
    if level == "org":
        raise ValueError("Org limits are not available yet: the usage log has no org id.")
    if f.get("metric") not in {c for c, _ in AILimit.METRICS}:
        raise ValueError("metric must be cost_usd, tokens or messages.")
    if f.get("period") not in {c for c, _ in AILimit.PERIODS}:
        raise ValueError("period must be day, month or custom.")
    if f.get("action_at_100") not in {c for c, _ in AILimit.ACTIONS}:
        raise ValueError("action_at_100 must be hard_stop, fallback_cheaper or alert_only.")
    if f.get("override_type") not in {c for c, _ in AILimit.OVERRIDES}:
        raise ValueError("override_type is not known.")
    ot = f["override_type"]
    if ot and level != "user":
        raise ValueError("override_type is only for user limits.")

    amount = f.get("amount")
    if amount is None or not amount.is_finite() or not 0 <= amount <= MAX_AMOUNT:
        raise ValueError("amount must be a number of 0 or more.")
    if f["metric"] != "cost_usd" and amount != amount.to_integral():
        raise ValueError("amount must be a whole number for tokens and messages.")

    groups = _group_keys()
    if f.get("feature_group") and f["feature_group"] not in groups:
        raise ValueError("feature_group is not a known group.")
    target = f.get("target", "")
    if level == "global":
        if target:
            raise ValueError("A global limit has no target.")
    elif level == "feature":
        if target not in groups:
            raise ValueError("target must be a feature group key.")
        if f.get("feature_group"):
            raise ValueError("A feature limit uses target for the group; leave feature_group empty.")
    elif level == "package":
        from api.billing.models import Package

        if not Package.objects.filter(code=target).exists():
            raise ValueError("target must be a package code.")
    elif level == "user":
        if not target.isdigit():
            raise ValueError("target must be a user id.")
        u = user_model_cls.objects.filter(pk=int(target)).first()
        if u is None:
            raise ValueError("That user does not exist.")
        if ot == "unlimited" and not u.is_staff:
            raise ValueError("Unlimited is for staff users only.")
    elif not target.isdigit():
        raise ValueError("target must be an id.")

    if ot == "block":
        f["amount"], f["action_at_100"] = Decimal(0), "hard_stop"
    elif ot == "unlimited":
        f["amount"], f["action_at_100"], f["metric"], f["period"] = Decimal(0), "hard_stop", "messages", "day"
    if f["period"] == "custom":
        if not f.get("period_start") or not f.get("period_end") or f["period_start"] >= f["period_end"]:
            raise ValueError("A custom period needs period_start before period_end.")
    else:
        f["period_start"] = f["period_end"] = None
    if f.get("active_from") and f.get("active_to") and f["active_from"] >= f["active_to"]:
        raise ValueError("active_from must be before active_to.")
    return f


_LIMIT_DEFAULTS = {
    "level": "", "target": "", "feature_group": "", "metric": "cost_usd", "amount": None, "period": "",
    "period_start": None, "period_end": None, "thresholds": [], "action_at_100": "hard_stop",
    "active_from": None, "active_to": None, "override_type": "", "enabled": True,
}
_LIMIT_FIELDS = tuple(_LIMIT_DEFAULTS)


def _snap(x):
    return {k: (str(v) if k == "amount" or hasattr(v, "isoformat") else v) for k, v in
            ((k, getattr(x, k)) for k in _LIMIT_FIELDS)}


def _clash(f, pk=None):
    from .models import AILimit

    if f["period"] == "custom":
        return False
    q = AILimit.objects.filter(
        level=f["level"], target=f["target"], feature_group=f["feature_group"], metric=f["metric"],
        period=f["period"],
    )
    return q.exclude(pk=pk).exists() if pk else q.exists()


class LimitsView(_Base):
    def get(self, request):
        from services import ai_limits

        from .models import AICostControl, AIFeatureGroup, AILimit

        floor_g, floor_u = ai_budget._cap("AI_DAILY_CALL_MAX", 1500), ai_budget._cap("AI_USER_DAILY_CALL_MAX", 50)
        ctl = AICostControl.get()
        return Response({
            "results": [_limit_json(x) for x in AILimit.objects.all()],
            "needs_global_cap": ai_limits.needs_global_cap(),
            "system_floor": {
                "source": "env", "read_only": True, "AI_DAILY_CALL_MAX": floor_g, "AI_USER_DAILY_CALL_MAX": floor_u,
                "note": "The env caps are always enforced. A saved limit can only be stricter, never remove them.",
                "today": ai_budget.floor_status(),
            },
            "paused": ctl.paused, "show_egp": ctl.show_egp,
            "groups": [_group_json(g) for g in AIFeatureGroup.objects.all()],
        })

    def post(self, request):
        from django.contrib.auth import get_user_model

        from .models import AILimit

        bad, reason = self._guard(request)
        if bad:
            return bad
        try:
            f = _clean_limit(request.data, _LIMIT_DEFAULTS, get_user_model(), creating=True)
        except ValueError as exc:
            return _err(str(exc))
        if _clash(f):
            return _err("A limit with the same level, target, feature group, metric and period exists. Change it instead.",
                        status.HTTP_409_CONFLICT)
        with transaction.atomic():
            x = AILimit.objects.create(created_by=request.user, **f)
            audit.record(request.user, "create", "AILimit", object_id=x.pk, object_repr=str(x),
                         changes={"after": _snap(x)}, request=request, reason=reason)
        _flush()
        return Response(_limit_json(x), status=201)


class LimitDetailView(_Base):
    def patch(self, request, pk):
        from django.contrib.auth import get_user_model

        from .models import AILimit

        bad, reason = self._guard(request)
        if bad:
            return bad
        with transaction.atomic():
            x = AILimit.objects.select_for_update().filter(pk=pk).first()
            if x is None:
                return _err("Not found.", status.HTTP_404_NOT_FOUND)
            before = _snap(x)
            try:
                f = _clean_limit(request.data, {k: getattr(x, k) for k in _LIMIT_FIELDS}, get_user_model())
            except ValueError as exc:
                return _err(str(exc))
            if _clash(f, pk):
                return _err("Another limit has the same level, target, feature group, metric and period.",
                            status.HTTP_409_CONFLICT)
            for k, v in f.items():
                setattr(x, k, v)
            x.save()
            audit.record(request.user, "update", "AILimit", object_id=x.pk, object_repr=str(x),
                         changes={"before": before, "after": _snap(x)}, request=request, reason=reason)
        _flush()
        return Response(_limit_json(x))

    def delete(self, request, pk):
        from .models import AILimit

        bad, reason = self._guard(request)
        if bad:
            return bad
        with transaction.atomic():
            x = AILimit.objects.select_for_update().filter(pk=pk).first()
            if x is None:
                return _err("Not found.", status.HTTP_404_NOT_FOUND)
            before, label = _snap(x), str(x)
            audit.record(request.user, "delete", "AILimit", object_id=pk, object_repr=label,
                         changes={"before": before}, request=request, reason=reason)
            x.delete()
        _flush()
        return Response(status=204)


class UserOverridesView(_Base):
    """POST body: {user_ids: [..], override_type: raise|lower|block|unlimited, metric, amount, period,
    action_at_100, thresholds, reason}. All users or none: one bad user refuses the whole request."""

    def post(self, request):
        from django.contrib.auth import get_user_model

        from .models import AILimit

        bad, reason = self._guard(request)
        if bad:
            return bad
        data = request.data
        ids = data.get("user_ids")
        if (
            not isinstance(ids, list) or not ids or len(ids) > MAX_BULK_USERS
            or any(isinstance(i, bool) or not isinstance(i, int) or i <= 0 for i in ids)
        ):
            return _err(f"user_ids must be a list of 1 to {MAX_BULK_USERS} user ids.")
        if data.get("override_type") not in ("raise", "lower", "block", "unlimited"):
            return _err("override_type must be raise, lower, block or unlimited.")
        if data["override_type"] in ("raise", "lower") and "amount" not in data:
            return _err("amount is required for raise and lower.")
        base = {**_LIMIT_DEFAULTS, "level": "user", "metric": "messages", "amount": Decimal(0)}
        plan = []
        for uid in dict.fromkeys(ids):
            try:
                f = _clean_limit({**data, "level": "user", "target": str(uid)}, base, get_user_model(), creating=True)
            except ValueError as exc:
                return _err(f"user {uid}: {exc}")
            plan.append(f)
        out = []
        with transaction.atomic():
            for f in plan:
                x = AILimit.objects.select_for_update().filter(
                    level="user", target=f["target"], feature_group="", metric=f["metric"], period=f["period"]
                ).exclude(period="custom").first()
                before = _snap(x) if x else None
                if x is None:
                    x = AILimit.objects.create(created_by=request.user, **f)
                else:
                    for k, v in f.items():
                        setattr(x, k, v)
                    x.save()
                audit.record(request.user, "update" if before else "create", "AILimit", object_id=x.pk,
                             object_repr=str(x), changes={"before": before, "after": _snap(x), "bulk": True},
                             request=request, reason=reason)
                out.append(_limit_json(x))
        _flush()
        return Response({"count": len(out), "results": out}, status=201)


def _clean_group(data, base):
    f = dict(base)
    for k in ("key", "name_en", "name_ar"):
        if k in data:
            if not isinstance(data[k], str):
                raise ValueError(f"{k} must be text.")
            f[k] = data[k].strip()
    if "enabled" in data:
        if not isinstance(data["enabled"], bool):
            raise ValueError("enabled must be true or false.")
        f["enabled"] = data["enabled"]
    if "sort_order" in data:
        v = data["sort_order"]
        if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 100000:
            raise ValueError("sort_order must be a whole number.")
        f["sort_order"] = v
    if "patterns" in data:
        p = data["patterns"]
        if not isinstance(p, list) or len(p) > 30 or any(
            not isinstance(i, str) or not i.strip() or len(i) > 60 for i in p
        ):
            raise ValueError("patterns must be a list of up to 30 short texts.")
        f["patterns"] = [i.strip() for i in p]
    import re

    if not re.fullmatch(r"[a-z0-9_-]{1,40}", f.get("key", "")) or f["key"] == "other":
        raise ValueError('key must be 1 to 40 characters a-z, 0-9, _ or -, and not "other".')
    if not f.get("name_en") or len(f["name_en"]) > 80 or len(f.get("name_ar", "")) > 80:
        raise ValueError("name_en is required; names are 80 characters or fewer.")
    return f


class FeatureGroupsView(_Base):
    def get(self, request):
        from .models import AIFeatureGroup

        return Response({"results": [_group_json(g) for g in AIFeatureGroup.objects.all()]})

    def post(self, request):
        from .models import AIFeatureGroup

        bad, reason = self._guard(request)
        if bad:
            return bad
        try:
            f = _clean_group(request.data, {"key": "", "name_en": "", "name_ar": "", "patterns": [],
                                            "enabled": True, "sort_order": 100})
        except ValueError as exc:
            return _err(str(exc))
        if AIFeatureGroup.objects.filter(key=f["key"]).exists():
            return _err("A group with this key exists.", status.HTTP_409_CONFLICT)
        with transaction.atomic():
            g = AIFeatureGroup.objects.create(**f)
            audit.record(request.user, "create", "AIFeatureGroup", object_id=g.pk, object_repr=g.key,
                         changes={"after": _group_json(g)}, request=request, reason=reason)
        _flush()
        return Response(_group_json(g), status=201)


class FeatureGroupDetailView(_Base):
    def patch(self, request, pk):
        from .models import AIFeatureGroup

        bad, reason = self._guard(request)
        if bad:
            return bad
        with transaction.atomic():
            g = AIFeatureGroup.objects.select_for_update().filter(pk=pk).first()
            if g is None:
                return _err("Not found.", status.HTTP_404_NOT_FOUND)
            before = _group_json(g)
            try:
                f = _clean_group(request.data, {k: getattr(g, k) for k in
                                                ("key", "name_en", "name_ar", "patterns", "enabled", "sort_order")})
            except ValueError as exc:
                return _err(str(exc))
            if f["key"] != g.key:
                return _err("The key of a group cannot change: limits point to it.")
            for k, v in f.items():
                setattr(g, k, v)
            g.save()
            audit.record(request.user, "update", "AIFeatureGroup", object_id=g.pk, object_repr=g.key,
                         changes={"before": before, "after": _group_json(g)}, request=request, reason=reason)
        _flush()
        return Response(_group_json(g))

    def delete(self, request, pk):
        from .models import AIFeatureGroup, AILimit

        bad, reason = self._guard(request)
        if bad:
            return bad
        with transaction.atomic():
            g = AIFeatureGroup.objects.select_for_update().filter(pk=pk).first()
            if g is None:
                return _err("Not found.", status.HTTP_404_NOT_FOUND)
            from django.db.models import Q

            if AILimit.objects.filter(Q(level="feature", target=g.key) | Q(feature_group=g.key)).exists():
                return _err("Limits still use this group. Change or remove them first.", status.HTTP_409_CONFLICT)
            before = _group_json(g)
            audit.record(request.user, "delete", "AIFeatureGroup", object_id=pk, object_repr=g.key,
                         changes={"before": before}, request=request, reason=reason)
            g.delete()
        _flush()
        return Response(status=204)


class PauseView(_Base):
    """GET the pause-all switch (read live). POST {paused: bool, reason}."""

    def get(self, request):
        from .models import AICostControl

        c = AICostControl.get()
        return Response({"paused": c.paused, "paused_reason": c.paused_reason, "paused_at": c.paused_at,
                         "paused_by": c.paused_by_id})

    def post(self, request):
        from .models import AICostControl

        bad, reason = self._guard(request)
        if bad:
            return bad
        paused = request.data.get("paused")
        if not isinstance(paused, bool):
            return _err("paused must be true or false.")
        with transaction.atomic():
            c = AICostControl.objects.select_for_update().get_or_create(pk=1)[0]
            before = c.paused
            c.paused = paused
            c.paused_reason = reason if paused else ""
            c.paused_at = timezone.now() if paused else None
            c.paused_by = request.user if paused else None
            c.save()
            audit.record(request.user, "update", "AICostControl", object_id=1, object_repr="pause-all",
                         changes={"paused": {"before": before, "after": paused}}, request=request, reason=reason)
        _flush()
        return Response({"paused": c.paused, "paused_reason": c.paused_reason, "paused_at": c.paused_at,
                         "paused_by": c.paused_by_id})


class FxView(_Base):
    """The FX setting. GET {show_egp, usd_per_egp, sample_egp_for_1_usd}; POST {show_egp: bool, reason}.

    The rate itself is the admin-edited ExchangeRate row (payments), not edited here.
    """

    def _state(self):
        from services import ai_limits

        from .models import AICostControl

        return {"show_egp": AICostControl.get().show_egp,
                "egp_for_1_usd": (lambda v: str(v) if v is not None else None)(ai_limits.usd_to_egp(1))}

    def get(self, request):
        return Response(self._state())

    def post(self, request):
        from .models import AICostControl

        bad, reason = self._guard(request)
        if bad:
            return bad
        show = request.data.get("show_egp")
        if not isinstance(show, bool):
            return _err("show_egp must be true or false.")
        with transaction.atomic():
            c = AICostControl.objects.select_for_update().get_or_create(pk=1)[0]
            before = c.show_egp
            c.show_egp = show
            c.save()
            audit.record(request.user, "update", "AICostControl", object_id=1, object_repr="fx",
                         changes={"show_egp": {"before": before, "after": show}}, request=request, reason=reason)
        _flush()
        return Response(self._state())
