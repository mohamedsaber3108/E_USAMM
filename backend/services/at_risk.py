"""P20-A1 T10: an explainable at-risk score for one learner. Staff only.

The score is the sum of the weights of the factors that fire, capped at 100. Every factor,
weight, day count and band lives in one settings row (analytics.AtRiskSettings). The values
below are only the defaults used before staff change anything.

Signals are reused, not recomputed:
- last activity: the same three sources as services.segments (sign-in, enrolment touched,
  presence beat);
- missed sessions and open staff tasks: the program learner state (api.programs.learner_state,
  AtRiskTask), which already applies the cohort rules.
"""

import copy
import logging
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

DEFAULTS = {
    "factors": {
        "never_activated": {"enabled": True, "weight": 30, "min_days": 3},
        "inactive": {"enabled": True, "weight": 35, "days": 14},
        "missed_sessions": {"enabled": True, "weight": 25},
        "open_staff_tasks": {"enabled": True, "weight": 10},
    },
    "bands": {"medium": 30, "high": 60},
}

# factor -> (English, Arabic) names for staff screens.
LABELS = {
    "never_activated": ("Never activated", "لم يبدأ بعد"),
    "inactive": ("Inactive for too long", "غير نشط منذ فترة طويلة"),
    "missed_sessions": ("Missed the last sessions", "غاب عن آخر الجلسات"),
    "open_staff_tasks": ("Open at-risk task for staff", "مهمة متابعة مفتوحة للفريق"),
}
BAND_LABELS = {"low": ("Low", "منخفض"), "medium": ("Medium", "متوسط"), "high": ("High", "مرتفع")}
PARAMS = {"never_activated": ("min_days",), "inactive": ("days",)}  # extra whole-number settings per factor
MAX_DAYS = 365


def enabled():
    return bool(getattr(settings, "OPS_AT_RISK_ENABLED", False))


def _whole(value, lo, hi, name):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValidationError(f"{name} must be a whole number from {lo} to {hi}")
    return value


def validate_config(raw):
    """A clean full config from a partial one, or ValidationError. Unknown keys are refused."""
    if not isinstance(raw, dict) or set(raw) - {"factors", "bands"}:
        raise ValidationError("config must have only 'factors' and 'bands'")
    out = copy.deepcopy(DEFAULTS)
    factors = raw.get("factors", {})
    if not isinstance(factors, dict) or set(factors) - set(DEFAULTS["factors"]):
        raise ValidationError("unknown factor")
    for key, given in factors.items():
        allowed = {"enabled", "weight", *PARAMS.get(key, ())}
        if not isinstance(given, dict) or set(given) - allowed:
            raise ValidationError(f"{key}: unknown setting")
        for name, value in given.items():
            if name == "enabled":
                if not isinstance(value, bool):
                    raise ValidationError(f"{key}.enabled must be true or false")
            elif name == "weight":
                _whole(value, 0, 100, f"{key}.weight")
            else:
                _whole(value, 1, MAX_DAYS, f"{key}.{name}")
            out["factors"][key][name] = value
    bands = raw.get("bands", {})
    if not isinstance(bands, dict) or set(bands) - {"medium", "high"}:
        raise ValidationError("bands may only set 'medium' and 'high'")
    for name, value in bands.items():
        out["bands"][name] = _whole(value, 1, 100, f"bands.{name}")
    if out["bands"]["medium"] >= out["bands"]["high"]:
        raise ValidationError("bands.medium must be lower than bands.high")
    return out


def load_config():
    """The stored config merged over the defaults. A bad stored value falls back to the defaults."""
    from api.analytics.models import AtRiskSettings

    row = AtRiskSettings.objects.first()
    if row is None:
        return copy.deepcopy(DEFAULTS)
    try:
        return validate_config(row.config or {})
    except ValidationError:
        logger.error("at_risk: stored settings are invalid, defaults used")
        return copy.deepcopy(DEFAULTS)


def save_config(raw, actor, request=None, reason=""):
    """Validate and store. The change is audited in the same transaction. Returns the clean config."""
    from api.analytics.models import AtRiskSettings
    from api.core.audit import record

    clean = validate_config(raw)
    with transaction.atomic():
        row = AtRiskSettings.objects.select_for_update().first() or AtRiskSettings()
        before = row.config or copy.deepcopy(DEFAULTS)
        row.config, row.updated_by = clean, actor
        row.save()
        record(actor, "at_risk_settings_changed", "AtRiskSettings", object_id=row.pk,
               object_repr="at-risk settings", changes={"before": before, "after": clean},
               request=request, reason=reason or None)
    return clean


def last_activity(user):
    """Newest sign-in, enrolment touch or presence beat, or None."""
    from api.analytics.models import LearnerDailyPresence
    from api.courses.models import CourseEnrollment
    from django.db.models import Max

    times = [
        user.last_login,
        CourseEnrollment.objects.filter(user=user).aggregate(t=Max("last_accessed_at"))["t"],
        LearnerDailyPresence.objects.filter(user=user).aggregate(t=Max("last_seen"))["t"],
    ]
    times = [t for t in times if t]
    return max(times) if times else None


def _cohort_facts(user):
    from api.programs import learner_state
    from api.programs.models import AtRiskTask, Cohort, LearnerCohortState

    rows = LearnerCohortState.objects.filter(
        user=user, state=LearnerCohortState.AT_RISK, cohort__status=Cohort.STATUS_RUNNING
    )
    missed = sum(1 for r in rows if learner_state.REASON_MISSED in (r.reasons or []))
    tasks = AtRiskTask.objects.filter(user=user, status=AtRiskTask.STATUS_OPEN).count()
    return missed, tasks


def score(user, now=None, config=None):
    """{'score', 'band', 'factors': [...]} for one learner. Every factor lists what it saw."""
    now = now or timezone.now()
    cfg = config or load_config()
    f = cfg["factors"]
    last = last_activity(user)
    missed, tasks = _cohort_facts(user)
    seen = {
        "never_activated": (
            last is None and user.date_joined <= now - timedelta(days=f["never_activated"]["min_days"]),
            {"joined": user.date_joined.isoformat(), "min_days": f["never_activated"]["min_days"]},
        ),
        "inactive": (
            last is not None and last < now - timedelta(days=f["inactive"]["days"]),
            {"last_activity": last.isoformat() if last else None, "days": f["inactive"]["days"]},
        ),
        "missed_sessions": (missed > 0, {"cohorts": missed}),
        "open_staff_tasks": (tasks > 0, {"tasks": tasks}),
    }
    rows, total = [], 0
    for key, (fired, evidence) in seen.items():
        on = f[key]["enabled"]
        points = f[key]["weight"] if (on and fired) else 0
        total += points
        rows.append({
            "key": key, "label_en": LABELS[key][0], "label_ar": LABELS[key][1],
            "enabled": on, "weight": f[key]["weight"], "fired": bool(on and fired),
            "points": points, "evidence": evidence,
        })
    total = min(total, 100)
    band = "high" if total >= cfg["bands"]["high"] else "medium" if total >= cfg["bands"]["medium"] else "low"
    return {
        "user_id": user.pk, "score": total, "band": band,
        "band_label_en": BAND_LABELS[band][0], "band_label_ar": BAND_LABELS[band][1],
        "factors": rows, "bands": cfg["bands"],
    }


POOL_LIMIT = 2000


def high_risk_user_ids(now=None, limit=POOL_LIMIT):
    """Ids of learners in the high band, for the at_risk_high automation.

    shortcut: scores a pool of never-activated, long-inactive and cohort at-risk learners one by one
    (a few queries each, capped at `limit`). Move to a stored score column if the pool outgrows it.
    """
    from api.programs.models import LearnerCohortState
    from services import segments

    now = now or timezone.now()
    cfg = load_config()
    days = cfg["factors"]["inactive"]["days"]
    from django.contrib.auth import get_user_model

    User = get_user_model()
    ids = set(segments.build_queryset({"kind": "never_activated"}, now).values_list("pk", flat=True)[:limit])
    ids |= set(segments.build_queryset({"kind": "inactive", "days": days}, now).values_list("pk", flat=True)[:limit])
    ids |= set(
        LearnerCohortState.objects.filter(state=LearnerCohortState.AT_RISK).values_list("user_id", flat=True)[:limit]
    )
    out = []
    for user in User.objects.filter(pk__in=ids, is_active=True, is_staff=False).order_by("pk")[:limit]:
        if score(user, now, cfg)["band"] == "high":
            out.append(user.pk)
    return out
