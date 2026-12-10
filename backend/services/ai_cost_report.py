"""AI cost control B: read-only reports over AIUsageLog and the limits of part A.

Nothing here writes. Every number comes from the database with values().annotate (no per-row
queries). All dates and the "today" and "month" windows are UTC (the same windows the limits engine
uses, services.ai_limits._window).

Cost of a row = stored cost_usd, else tokens x list price of its model (the same rule as
services.ai_limits._cost), done inside the query with CASE so top-N is cut by the database.

shortcut: the package breakdown gives each user's newest active package (one per user); a user with
two active packages is counted once. Upgrade when a per-package cost split is needed.
"""

import calendar
import logging
from datetime import date, datetime, timedelta, timezone as dt_tz
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Case, Count, F, FloatField, OuterRef, Q, Subquery, Sum, Value, When
from django.db.models.functions import Cast, Coalesce

logger = logging.getLogger(__name__)

TIME_ZONE = "UTC"
MAX_DAYS = 366  # longest date range a caller may ask for
MAX_TOP = 100  # largest top-N
DEFAULT_TOP = 20
MAX_CAPS = 200  # limit rows measured in the summary
MAX_ALERTS = 500
CSV_MAX_ROWS = 5000
CSV_CUT_NOTE = "# CUT: more rows exist than the export limit; narrow the dates or use the API with top"
DIMENSIONS = ("feature", "package", "cohort", "program", "user")
CSV_COLUMNS = ["dimension", "key", "label", "cost_usd", "tokens", "calls", "limit_ids"]
PROJECTION_METHOD = (
    "linear: month_to_date / elapsed_days * days_in_month. elapsed_days runs from 00:00 UTC on the 1st "
    "to now. It ignores weekends, launches and any growth, so treat it as a rough guide."
)
LOW_CONFIDENCE_DAYS = 3  # under this many elapsed days the projection is flagged low_confidence


def _log():
    from api.core.models import AIUsageLog

    return AIUsageLog.objects


def _utc(now=None):
    from django.utils import timezone

    return (now or timezone.now()).astimezone(dt_tz.utc)


def _cost_expr():
    """SQL expression: cost_usd, else tokens x list price per model, else 0."""
    from services.ai_budget import _prices

    whens = [
        When(
            model_id=m,
            then=Cast(F("input_tokens"), FloatField()) * (float(p_in) / 1000.0)
            + Cast(F("output_tokens"), FloatField()) * (float(p_out) / 1000.0),
        )
        for m, (p_in, p_out) in _prices().items()
    ]
    priced = Case(*whens, default=Value(0.0), output_field=FloatField()) if whens else Value(0.0)
    return Coalesce(Cast("cost_usd", FloatField()), priced, output_field=FloatField())


def _agg():
    return {"usd": Sum(_cost_expr()), "tokens": Sum("total_tokens"), "calls": Count("id")}


def _money(usd):
    return round(float(usd or 0), 6)


def converter():
    """A function usd -> EGP Decimal or None. Reads the show_egp setting and the rate ONCE.

    Same rule as services.ai_limits.usd_to_egp: the admin-edited active USD ExchangeRate
    (payments.fx, 1 EGP = rate USD); none, or show_egp off, or a stale rate: None. No constants.
    """
    from api.admin_ai.models import AICostControl

    none = lambda usd: None  # noqa: E731
    try:
        if not AICostControl.get().show_egp:
            return none
        from api.payments.fx import ManualAdminRateProvider

        found = ManualAdminRateProvider().get_rate("USD")
        rate = Decimal(str(found[0])) if found and found[0] else Decimal(0)
    except Exception:
        logger.exception("ai_cost_report: EGP rate not read")
        return none
    if rate <= 0:
        return none
    return lambda usd: (Decimal(str(usd)) / rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ---- date range --------------------------------------------------------------------------------


def parse_range(params, now=None):
    """(start, end_exclusive, from_date, to_date) in UTC. `from` and `to` are YYYY-MM-DD, both inclusive.

    Default is the first of this month to today. Raises ValueError with a message for the caller.
    """
    today = _utc(now).date()

    def one(name, default):
        raw = params.get(name)
        if raw in (None, ""):
            return default
        try:
            return date.fromisoformat(str(raw))
        except ValueError:
            raise ValueError(f"{name} must be a date like 2026-12-31.")

    d_from, d_to = one("from", today.replace(day=1)), one("to", today)
    if d_from > d_to:
        raise ValueError("from must not be after to.")
    if (d_to - d_from).days + 1 > MAX_DAYS:
        raise ValueError(f"The date range may not be longer than {MAX_DAYS} days.")
    start = datetime(d_from.year, d_from.month, d_from.day, tzinfo=dt_tz.utc)
    end = datetime(d_to.year, d_to.month, d_to.day, tzinfo=dt_tz.utc) + timedelta(days=1)
    return start, end, d_from, d_to


def parse_top(params):
    raw = params.get("top")
    if raw in (None, ""):
        return DEFAULT_TOP
    try:
        n = int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"top must be a whole number from 1 to {MAX_TOP}.")
    if not 1 <= n <= MAX_TOP:
        raise ValueError(f"top must be a whole number from 1 to {MAX_TOP}.")
    return n


def parse_dims(params, single=False):
    raw = params.get("by")
    if raw in (None, ""):
        if single:
            raise ValueError("by is required: one of " + ", ".join(DIMENSIONS) + ".")
        return list(DIMENSIONS)
    dims = [d.strip() for d in str(raw).split(",") if d.strip()]
    if not dims or any(d not in DIMENSIONS for d in dims) or (single and len(dims) != 1):
        raise ValueError("by must be " + ("one of " if single else "a list of ") + ", ".join(DIMENSIONS) + ".")
    return list(dict.fromkeys(dims))


def _window(start, end):
    return Q(created_at__gte=start, created_at__lt=end)


def _totals(start, end):
    r = _log().filter(_window(start, end)).aggregate(**_agg())
    return {"usd": _money(r["usd"]), "tokens": int(r["tokens"] or 0), "calls": r["calls"]}


def with_egp(t, egp):
    return {**t, "egp": egp(t["usd"])}


# ---- 1. summary --------------------------------------------------------------------------------


def _state(pct, thresholds):
    if pct is None:
        return None
    if pct >= 100:
        return "over"
    return "alert" if any(pct >= t for t in (thresholds or [])) else "ok"


def _caps(now):
    """Every enabled limit with today's use and pct. Package limits are per user, so they have no total."""
    from api.admin_ai.models import AILimit
    from services import ai_limits

    rows = list(AILimit.objects.filter(enabled=True).order_by("level", "target", "metric", "period", "id")[: MAX_CAPS + 1])
    truncated = len(rows) > MAX_CAPS
    out = []
    for x in rows[:MAX_CAPS]:
        item = {
            "limit_id": x.pk, "level": x.level, "target": x.target, "feature_group": x.feature_group,
            "metric": x.metric, "period": x.period, "amount": str(x.amount), "action_at_100": x.action_at_100,
            "override_type": x.override_type, "thresholds": list(x.thresholds or []),
            "per_user": x.level == "package", "used": None, "pct": None, "state": None, "period_key": "",
        }
        try:
            if x.level == "package":
                pass
            elif x.level == "org":
                item["note"] = "org limits are stored, not enforced yet"
            else:
                u = ai_limits.limit_usage(x, int(x.target) if x.level == "user" else None, now)
                item.update(used=u["used"], pct=u["pct"], period_key=u["period_key"])
                item["state"] = _state(u["pct"], x.thresholds) if u["period_key"] else None
        except Exception:
            item["note"] = "usage could not be read"
        out.append(item)
    return out, truncated


def summary(now=None):
    from services import ai_budget, ai_limits

    now = _utc(now)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = day_start.replace(day=1)
    far = now + timedelta(days=1)
    caps, truncated = _caps(now)
    egp = converter()
    return {
        "time_zone": TIME_ZONE,
        "as_of": now,
        "today": with_egp(_totals(day_start, far), egp),
        "month": with_egp(_totals(month_start, far), egp),
        "egp_available": egp(1) is not None,
        "caps": caps,
        "caps_truncated": truncated,
        "env_floor": ai_budget.floor_status(),
        "needs_global_cap": ai_limits.needs_global_cap(),
    }


# ---- 2. breakdown ------------------------------------------------------------------------------


def _limit_index():
    from api.admin_ai.models import AILimit

    return list(AILimit.objects.filter(enabled=True).values_list("pk", "level", "target", "feature_group"))


def _ids_for(index, dim, key):
    """Ids of the enabled limits that name this row: its own level, or a feature_group narrowing."""
    k = "" if key is None else str(key)
    if dim == "feature":
        return [i for i, lv, t, fg in index if (lv == "feature" and t == k) or (lv != "feature" and fg == k and k)]
    return [i for i, lv, t, fg in index if lv == dim and t == k and k]


def _rows(qs, dim_field, top):
    return list(qs.values(dim_field).annotate(**_agg()).order_by("-usd", dim_field)[: top + 1])


def _finish(raw, key_field, top, index, dim, egp, labels=None):
    truncated = len(raw) > top
    rows = []
    for r in raw[:top]:
        key = r[key_field]
        rows.append({
            "key": key, "label": (labels or {}).get(key, "" if key is None else str(key)),
            "usd": _money(r["usd"]), "egp": egp(r["usd"] or 0), "tokens": int(r["tokens"] or 0),
            "calls": r["calls"], "limit_ids": _ids_for(index, dim, key),
        })
    return rows, truncated


def _by_feature(qs, index, egp):
    """Group by feature group. The distinct feature texts are few, so the merge is done here."""
    from api.admin_ai.models import AIFeatureGroup
    from services import ai_limits

    groups = ai_limits._config()["groups"]
    names = {g.key: g.name_en for g in AIFeatureGroup.objects.all()}
    names[ai_limits.OTHER] = "Other"
    merged = {}
    for r in qs.values("feature").annotate(**_agg()):
        g = ai_limits.group_of(r["feature"], groups)
        m = merged.setdefault(g["key"] if g else ai_limits.OTHER, {"usd": 0.0, "tokens": 0, "calls": 0})
        m["usd"] += float(r["usd"] or 0)
        m["tokens"] += int(r["tokens"] or 0)
        m["calls"] += r["calls"]
    rows = [
        {"key": k, "label": names.get(k, k), "usd": _money(v["usd"]), "egp": egp(v["usd"]),
         "tokens": v["tokens"], "calls": v["calls"], "limit_ids": _ids_for(index, "feature", k)}
        for k, v in merged.items()
    ]
    rows.sort(key=lambda r: (-r["usd"], r["key"]))
    return rows, False


def _by_package(qs, top, index, egp):
    from api.billing.models import UserPackage

    now = _utc()
    current = (
        UserPackage.objects.filter(user_id=OuterRef("user_id"), status__in=("active", "grace"), starts_at__lte=now)
        .filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now))
        .order_by("-starts_at", "-id")
        .values("package__code")[:1]
    )
    raw = _rows(qs.annotate(pkg=Subquery(current)), "pkg", top)
    return _finish(raw, "pkg", top, index, "package", egp)


def _by_user(qs, top, index, egp):
    from django.contrib.auth import get_user_model

    raw = _rows(qs, "user_id", top)
    ids = [r["user_id"] for r in raw[:top] if r["user_id"] is not None]
    labels = dict(get_user_model().objects.filter(pk__in=ids).values_list("pk", "email"))
    return _finish(raw, "user_id", top, index, "user", egp, labels)


def breakdown(start, end, dims=DIMENSIONS, top=DEFAULT_TOP, egp=None):
    """{dimension: {rows, truncated}}. Rows are cut to the top N by USD (feature groups are not cut)."""
    qs = _log().filter(_window(start, end))
    index = _limit_index()
    egp = egp or converter()
    out = {}
    for dim in dims:
        if dim == "feature":
            rows, cut = _by_feature(qs, index, egp)
        elif dim == "package":
            rows, cut = _by_package(qs, top, index, egp)
        elif dim == "user":
            rows, cut = _by_user(qs, top, index, egp)
        else:  # cohort, program: only calls made inside a program scope carry the id
            field = f"{dim}_id"
            raw = _rows(qs.filter(**{f"{field}__isnull": False}), field, top)
            rows, cut = _finish(raw, field, top, index, dim, egp)
        out[dim] = {"rows": rows, "truncated": cut}
    return out


# ---- 3. projection -----------------------------------------------------------------------------


def projection(now=None):
    from api.admin_ai.models import AILimit

    now = _utc(now)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    days_in_month = calendar.monthrange(now.year, now.month)[1]
    elapsed = (now - month_start).total_seconds() / 86400
    mtd = _totals(month_start, now + timedelta(seconds=1))
    scale = (days_in_month / elapsed) if elapsed > 0 else 0
    projected = {
        "usd": _money(mtd["usd"] * scale), "tokens": int(mtd["tokens"] * scale), "calls": int(mtd["calls"] * scale),
    }
    egp = converter()
    projected["egp"] = egp(projected["usd"])
    caps = []
    for x in AILimit.objects.filter(enabled=True, level="global", metric="cost_usd", period="month", feature_group=""):
        amount = float(x.amount)
        caps.append({
            "limit_id": x.pk, "amount": str(x.amount), "action_at_100": x.action_at_100,
            "projected_pct": None if amount <= 0 else round(projected["usd"] / amount * 100, 2),
            "will_exceed": projected["usd"] > amount,
        })
    return {
        "time_zone": TIME_ZONE, "as_of": now, "method": PROJECTION_METHOD, "month": f"{now:%Y-%m}",
        "elapsed_days": round(elapsed, 4), "days_in_month": days_in_month,
        "low_confidence": elapsed < LOW_CONFIDENCE_DAYS,
        "month_to_date": with_egp(mtd, egp), "projected_month_end": projected, "against_global_month_caps": caps,
    }


# ---- 4. alert history --------------------------------------------------------------------------


def alerts(start, end):
    """Rows of AILimitAlert fired in the period, newest first, at most MAX_ALERTS."""
    from api.admin_ai.models import AILimitAlert

    qs = AILimitAlert.objects.filter(fired_at__gte=start, fired_at__lt=end).select_related("limit")
    rows = list(qs.order_by("-fired_at", "-id")[: MAX_ALERTS + 1])
    out = []
    for a in rows[:MAX_ALERTS]:
        out.append({
            "id": a.pk, "fired_at": a.fired_at, "threshold": a.threshold, "period_key": a.period_key,
            "subject": a.subject, "used": a.used, "floor": a.floor, "limit_id": a.limit_id,
            "limit": None if a.limit is None else {
                "level": a.limit.level, "target": a.limit.target, "feature_group": a.limit.feature_group,
                "metric": a.limit.metric, "period": a.limit.period, "amount": str(a.limit.amount),
            },
        })
    return out, len(rows) > MAX_ALERTS


# ---- 5. CSV ------------------------------------------------------------------------------------


def csv_safe(value):
    """Stop spreadsheet formulas (same rule as api.people.service.csv_safe on main)."""
    from api.people.service import csv_safe as safe

    return safe(value)


def csv_text(start, end, dim):
    """(text, cut). One dimension, at most CSV_MAX_ROWS rows by USD. A cut adds a note line at the end."""
    import csv
    import io

    data = breakdown(start, end, [dim], CSV_MAX_ROWS, egp=lambda usd: None)[dim]  # CSV has no EGP column
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\r\n")
    w.writerow(CSV_COLUMNS)
    for r in data["rows"]:
        w.writerow([csv_safe(v) for v in (
            dim, r["key"], r["label"], f"{r['usd']:.6f}", r["tokens"], r["calls"], " ".join(map(str, r["limit_ids"])),
        )])
    if data["truncated"]:
        out.write(CSV_CUT_NOTE + "\r\n")
    return out.getvalue(), data["truncated"]


__all__ = ["summary", "breakdown", "projection", "alerts", "csv_text", "parse_range", "parse_top", "parse_dims"]
