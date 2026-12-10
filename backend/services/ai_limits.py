"""AI cost control engine: limits per level, resolved at the one gate (BedrockClient.invoke_model).

Rows are api.admin_ai.models.AILimit. For one call the gate asks check(feature) which limits apply to
(user, the user's active package, feature group, cohort/program from program_scope, global) and
returns one Decision.

PRECEDENCE (strictest wins):
  1. Pause-all (AICostControl.paused, read live, never cached) blocks every call.
  2. A feature group switched off blocks its calls ("off").
  3. A user with an enabled "unlimited" row skips every limit below (pause and feature-off still apply).
  4. Every other applicable limit is measured. A limit at or over 100% decides by action_at_100:
     any hard_stop -> block; else any fallback_cheaper -> fallback (cheaper model); alert_only never blocks.
  5. A user "raise" or "lower" row replaces the user's package limits for the same metric.
  Limits under 100% never change the decision; they only fire alerts (once per limit, period, threshold).

Who is counted: global and feature limits count everyone; package, user limits count that one user's
own usage (a package limit is an allowance per user of that package); cohort and program limits count
the whole cohort or program. A call made without a user (translation engine, commands) sees only
global, feature, cohort and program limits. org limits are stored but not enforced: AIUsageLog has
no org id yet.

Cache: config, usage sums and package lookups live 60 s in the Django cache, under a version key.
flush() (called on every limit, group, pause and FX save) bumps the version. Usage can therefore be
up to 60 s old, and calls already running are not counted: a hard stop is approximate.
Fail open: an engine error is logged and the call goes ahead (same as the older budgets).
"""

import logging
import time
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from django.core.cache import cache
from django.db.models import Count, Q, Sum
from django.utils import timezone

logger = logging.getLogger(__name__)

TTL = 60
_VER_KEY = "aicost:ver"
OTHER = "other"


@dataclass
class Decision:
    action: str = "allow"  # allow | block | fallback | off | paused
    limit_id: int = None
    level: str = ""
    reason: str = ""

    @property
    def blocks(self):
        return self.action in ("block", "off", "paused")

    @property
    def text(self):
        from services import ai_budget, ai_switches

        if self.action == "block":
            return ai_budget.BUDGET_REACHED_TEXT
        if self.action in ("off", "paused"):
            return ai_switches.SWITCHED_OFF_TEXT
        return ""


# ---- cache ------------------------------------------------------------------------------------


def _ver():
    cache.add(_VER_KEY, 1, None)
    return cache.get(_VER_KEY) or 1


def flush():
    """Drop cached limits, groups, usage sums and package lookups at once (a save calls this)."""
    cache.set(_VER_KEY, time.time_ns(), None)


def _config():
    key = f"aicost:{_ver()}:cfg"
    cfg = cache.get(key)
    if cfg is None:
        from api.admin_ai.models import AIFeatureGroup, AILimit

        cfg = {
            "limits": [
                {
                    "pk": x.pk, "level": x.level, "target": x.target, "feature_group": x.feature_group,
                    "metric": x.metric, "amount": x.amount, "period": x.period,
                    "period_start": x.period_start, "period_end": x.period_end,
                    "thresholds": list(x.thresholds or []), "action": x.action_at_100,
                    "active_from": x.active_from, "active_to": x.active_to, "override_type": x.override_type,
                }
                for x in AILimit.objects.filter(enabled=True)
            ],
            "groups": [
                {"key": g.key, "patterns": list(g.patterns or []), "enabled": g.enabled}
                for g in AIFeatureGroup.objects.all()
            ],
        }
        cache.set(key, cfg, TTL)
    return cfg


def is_paused():
    """Pause-all, read from the database on every call (never cached)."""
    from api.admin_ai.models import AICostControl

    return AICostControl.objects.filter(pk=1, paused=True).exists()


# ---- feature groups ---------------------------------------------------------------------------


def _match(feature, patterns):
    return any(feature.startswith(p[:-1]) if p.endswith("*") else feature == p for p in patterns)


def group_of(feature, groups):
    """The first group (by sort order) whose patterns match the stored feature text, else None."""
    for g in groups:
        if _match(feature, g["patterns"]):
            return g
    return None


def _group_q(key, groups):
    """Django filter for rows in one group: its patterns, minus rows an earlier group already took."""

    def q_for(patterns):
        q = Q(pk__in=[])
        for p in patterns:
            q |= Q(feature__startswith=p[:-1]) if p.endswith("*") else Q(feature=p)
        return q

    earlier = Q(pk__in=[])
    for g in groups:
        if g["key"] == key:
            return q_for(g["patterns"]) & ~earlier
        earlier |= q_for(g["patterns"])
    return ~earlier if key == OTHER else Q(pk__in=[])


# ---- usage ------------------------------------------------------------------------------------


def _window(lim, now):
    """(start, end or None, period_key) or None when a custom period is not running now."""
    p = lim["period"]
    if p == "day":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return start, None, f"{start:%Y-%m-%d}"
    if p == "month":
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return start, None, f"{start:%Y-%m}"
    s, e = lim["period_start"], lim["period_end"]
    if not s or not e or now < s or now >= e:
        return None
    return s, e, f"c{s:%Y%m%d%H%M}-{e:%Y%m%d%H%M}"


def _cost(rows):
    """USD: stored cost_usd, plus tokens x list price for older rows that have none."""
    from services.ai_budget import _prices

    total = float(rows.aggregate(s=Sum("cost_usd"))["s"] or 0)
    prices = _prices()
    for r in rows.filter(cost_usd__isnull=True).values("model_id").annotate(
        tin=Sum("input_tokens"), tout=Sum("output_tokens")
    ):
        p_in, p_out = prices.get(r["model_id"], (0.0, 0.0))
        total += (r["tin"] or 0) / 1000 * p_in + (r["tout"] or 0) / 1000 * p_out
    return total


def _measure(lim, user_id, groups, start, end):
    from api.core.models import AIUsageLog

    rows = AIUsageLog.objects.filter(created_at__gte=start)
    if end:
        rows = rows.filter(created_at__lt=end)
    level = lim["level"]
    if level in ("user", "package"):
        rows = rows.filter(user_id=user_id)
    elif level == "cohort":
        rows = rows.filter(cohort_id=int(lim["target"]))
    elif level == "program":
        rows = rows.filter(program_id=int(lim["target"]))
    group = lim["target"] if level == "feature" else lim["feature_group"]
    if group:
        rows = rows.filter(_group_q(group, groups))
    if lim["metric"] == "messages":
        return float(rows.filter(success=True).aggregate(n=Count("id"))["n"])
    if lim["metric"] == "tokens":
        return float(rows.aggregate(s=Sum("total_tokens"))["s"] or 0)
    return _cost(rows)


def _used(lim, user_id, groups, start, end, pkey):
    subject = user_id if lim["level"] in ("user", "package") else ""
    key = f"aicost:{_ver()}:u:{lim['pk']}:{subject}:{pkey}"
    hit = cache.get(key)
    if hit is None:
        hit = _measure(lim, user_id, groups, start, end)
        cache.set(key, hit, TTL)
    return hit


FLOOR_ALERT_PCT = 80


def floor_alert(name, cap, used, user_id=None):
    """Alert once per day when an env floor (calls per day) reaches 80%. Never raises.

    State is one AILimitAlert row per (floor name, day, threshold, user). Delivery is the same
    in-app plus P20 outbox mail as for limits.
    """
    try:
        if cap <= 0 or used * 100 < cap * FLOOR_ALERT_PCT:
            return
        subject = str(user_id) if user_id else ""
        pkey = f"{timezone.now():%Y-%m-%d}"
        mark = f"aicost:floor:{name}:{pkey}:{subject}"
        if not cache.add(mark, 1, 86400 * 2):
            return
        from api.admin_ai.models import AILimitAlert

        _row, created = AILimitAlert.objects.get_or_create(
            floor=name, period_key=pkey, threshold=FLOOR_ALERT_PCT, subject=subject,
            defaults={"used": Decimal(used)},
        )
        if created:
            lim = {"pk": name, "level": "floor", "target": name + (f" user {user_id}" if user_id else ""),
                   "metric": "messages", "period": "day", "amount": cap, "action": "hard_stop"}
            _deliver(lim, FLOOR_ALERT_PCT, used, pct_of(used, cap), subject, pkey)
    except Exception:
        logger.exception("ai_limits: floor alert not sent")


def pct_of(used, amount):
    amount = float(amount)
    return 100.0 if amount <= 0 else round(used / amount * 100, 2)


def _package_codes(user_id, now):
    key = f"aicost:{_ver()}:pk:{user_id}"
    codes = cache.get(key)
    if codes is None:
        from api.billing.models import UserPackage

        codes = sorted(
            set(
                UserPackage.objects.filter(user_id=user_id, status__in=("active", "grace"), starts_at__lte=now)
                .filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now))
                .values_list("package__code", flat=True)
            )
        )
        cache.set(key, codes, TTL)
    return codes


# ---- the decision -----------------------------------------------------------------------------


def _applies(lim, user_id, program_id, cohort_id, packages, group_key):
    level, target = lim["level"], lim["target"]
    if level == "org":
        return False  # shortcut: AIUsageLog has no org id; enforce org pools once it has one
    if level == "feature":
        return target == group_key
    if lim["feature_group"] and lim["feature_group"] != group_key:
        return False
    if level == "global":
        return True
    if level == "package":
        return bool(user_id) and target in packages
    if level == "user":
        return bool(user_id) and target == str(user_id)
    if level == "cohort":
        return cohort_id is not None and target == str(cohort_id)
    if level == "program":
        return program_id is not None and target == str(program_id)
    return False


def _scheduled(lim, now):
    return (not lim["active_from"] or lim["active_from"] <= now) and (not lim["active_to"] or now < lim["active_to"])


def check(feature=None, now=None):
    """Decide one call. Never raises: an engine error returns allow (and is logged)."""
    try:
        return _check(feature, now or timezone.now())
    except Exception:
        logger.exception("ai_limits: cannot decide, call goes ahead")
        return Decision()


def _check(feature, now):
    from services import ai_usage_log
    from services.ai_budget import _user_id

    if is_paused():
        return Decision("paused", reason="paused")
    cfg = _config()
    feat = ai_usage_log.full_feature(feature)
    group = group_of(feat, cfg["groups"])
    group_key = group["key"] if group else OTHER
    if group and not group["enabled"]:
        return Decision("off", level="feature", reason=group_key)

    user_id = _user_id.get()
    user_id = user_id if isinstance(user_id, int) and user_id else None
    program_id, cohort_id, _role = ai_usage_log._scope.get()
    packages = _package_codes(user_id, now) if user_id else []

    mine = [
        lim for lim in cfg["limits"]
        if _scheduled(lim, now) and _applies(lim, user_id, program_id, cohort_id, packages, group_key)
    ]
    if user_id and any(
        x["level"] == "user" and x["target"] == str(user_id) and x["override_type"] == "unlimited"
        for x in cfg["limits"] if _scheduled(x, now)
    ):
        return Decision()
    replaced = {x["metric"] for x in mine if x["level"] == "user" and x["override_type"] in ("raise", "lower")}
    mine = [x for x in mine if not (x["level"] == "package" and x["metric"] in replaced) and x["override_type"] != "unlimited"]

    block = fallback = None
    for lim in mine:
        win = _window(lim, now)
        if win is None:
            continue
        start, end, pkey = win
        used = _used(lim, user_id, cfg["groups"], start, end, pkey)
        pct = pct_of(used, lim["amount"])
        for t in sorted(set(lim["thresholds"]) | {100}):
            if pct >= t:
                _fire_once(lim, pkey, t, used, pct, user_id)
        if pct >= 100:
            hit = Decision("block" if lim["action"] == "hard_stop" else "fallback", lim["pk"], lim["level"], lim["metric"])
            if lim["action"] == "hard_stop":
                block = block or hit
            elif lim["action"] == "fallback_cheaper":
                fallback = fallback or hit
    return block or fallback or Decision()


def blocked_decision(task=None):
    """The Decision when the call must not be made, else None. For the callers that only pre-check."""
    d = check(task)
    return d if d.blocks else None


# ---- alerts -----------------------------------------------------------------------------------


def _fire_once(lim, pkey, threshold, used, pct, user_id):
    subject = str(user_id) if lim["level"] in ("user", "package") and user_id else ""
    mark = f"aicost:fired:{lim['pk']}:{pkey}:{threshold}:{subject}"
    if not cache.add(mark, 1, 86400 * 40):
        return  # already handled in this period
    try:
        from django.db import transaction

        from api.admin_ai.models import AILimitAlert

        with transaction.atomic():
            _row, created = AILimitAlert.objects.get_or_create(
                limit_id=lim["pk"], period_key=pkey, threshold=threshold, subject=subject,
                defaults={"used": Decimal(str(round(used, 4)))},
            )
        if created:
            _deliver(lim, threshold, used, pct, subject, pkey)
    except Exception:
        logger.exception("ai_limits: alert not sent")
        cache.delete(mark)


def _deliver(lim, threshold, used, pct, subject, pkey=""):
    """In-app (staff inbox and a notification per Super Admin) and mail through the P20 outbox.

    Mail category is "transactional": it is on the allowlist and is never engagement mail, so it
    needs no unsubscribe or consent. Recipients are active Super Admins only.
    """
    from django.contrib.auth import get_user_model

    from api.admin_ai.admin_notifications import notify_admins
    from api.notifications import outbox
    from services.notification_service import NotificationService

    where = f"{lim['level']}{(':' + lim['target']) if lim['target'] else ''}"
    title_en = f"AI limit {threshold}% reached: {where} ({lim['metric']}/{lim['period']})"
    title_ar = f"تم بلوغ {threshold}% من حد الذكاء الاصطناعي: {where}"
    body_en = f"Used {round(used, 4)} of {lim['amount']} ({pct}%). Action at 100%: {lim['action']}."
    body_ar = f"المستخدم {round(used, 4)} من {lim['amount']} ({pct}%). الإجراء عند 100%: {lim['action']}."
    notify_admins(
        "critical" if threshold >= 100 else "warning", "ai_cost", f"{title_en} / {title_ar}", f"{body_en} {body_ar}",
        dedup_key=f"ai_cost:{lim['pk']}:{threshold}:{subject}:{pkey}"[:120],
    )
    users = get_user_model().objects.filter(is_superuser=True, is_active=True)[:20]
    for u in users:
        try:
            NotificationService.create_notification(u, "system", f"{title_en} | {title_ar}", f"{body_en}\n{body_ar}")
            row = outbox.enqueue(
                u, "transactional", f"[E-USAM] {title_en}", f"<p>{title_en}</p><p>{body_en}</p><p dir='rtl'>{title_ar}</p><p dir='rtl'>{body_ar}</p>",
                f"{title_en}\n{body_en}\n{title_ar}\n{body_ar}", mode="auto",
                idempotency_key=f"aicost:{lim['pk']}:{threshold}:{subject}:{u.pk}:{pkey}"[:100],
            )
            if row is not None:
                outbox.release(row.pk)
        except Exception:
            logger.exception("ai_limits: alert mail not sent")


# ---- env floor override (ai_budget.reserve_call) ----------------------------------------------


def env_floor_overridden(user_id):
    """(global, user): True when a saved message cap replaces the env cap for that key.

    Global: an enabled global message limit per day with no feature group. User: an enabled user
    message limit per day for this user. The env cap stays the floor when none is saved.
    """
    try:
        lims = _config()["limits"]
        g = any(
            x["level"] == "global" and x["metric"] == "messages" and x["period"] == "day" and not x["feature_group"]
            for x in lims
        )
        u = bool(user_id) and any(
            x["level"] == "user" and x["target"] == str(user_id)
            and (x["override_type"] == "unlimited" or (x["metric"] == "messages" and x["period"] == "day"))
            for x in lims
        )
        return g, u
    except Exception:
        logger.exception("ai_limits: cannot read saved caps; env floor stays")
        return False, False


# ---- reads for the admin API and for the report item -------------------------------------------


def limit_usage(limit, user_id=None, now=None):
    """{'used', 'pct', 'period_key'} for one AILimit row (user_id for user and package levels)."""
    now = now or timezone.now()
    cfg = _config()
    lim = next((x for x in cfg["limits"] if x["pk"] == limit.pk), None)
    if lim is None:  # disabled rows are not in the cached config
        from api.admin_ai.models import AILimit

        x = AILimit.objects.get(pk=limit.pk)
        lim = {
            "pk": x.pk, "level": x.level, "target": x.target, "feature_group": x.feature_group, "metric": x.metric,
            "amount": x.amount, "period": x.period, "period_start": x.period_start, "period_end": x.period_end,
        }
    win = _window(lim, now)
    if win is None:
        return {"used": 0.0, "pct": 0.0, "period_key": ""}
    used = _used(lim, user_id, cfg["groups"], win[0], win[1], win[2])
    return {"used": used, "pct": pct_of(used, lim["amount"]), "period_key": win[2]}


def usd_to_egp(usd):
    """EGP for a USD amount from the admin-edited ExchangeRate (payments.fx), or None. No constants."""
    from api.admin_ai.models import AICostControl

    try:
        if not AICostControl.get().show_egp:
            return None
        from api.payments.fx import ManualAdminRateProvider

        found = ManualAdminRateProvider().get_rate("USD")  # 1 EGP = rate USD
        if not found or not found[0] or Decimal(str(found[0])) <= 0:
            return None
        return (Decimal(str(usd)) / Decimal(str(found[0]))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except Exception:
        logger.exception("ai_limits: EGP rate not read")
        return None


def needs_global_cap():
    """True until the owner saves an enabled global limit with no feature group (the safety cap)."""
    from api.admin_ai.models import AILimit

    return not AILimit.objects.filter(level="global", enabled=True, feature_group="").exists()
