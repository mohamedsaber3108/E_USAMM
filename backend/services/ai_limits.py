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

HOW EACH PATH FAILS
  - Cache read or write fails (Redis down): the cache is skipped, limits are read from the database
    and usage is measured from AIUsageLog. Limits still apply (slower). Alert marks fall back to the
    unique AILimitAlert row, so an alert still fires once.
  - Database read of limits or usage fails: the limit check fails OPEN (the call goes ahead), an
    error is logged and a critical admin notification "AI limits unreadable" is raised (once per
    open notification). The env floor (ai_budget.reserve_call) is separate and stays fail CLOSED:
    it needs the same database, so no call is made while the database is down.
  - The env floor is always enforced, whatever limit rows exist (see ai_budget.reserve_call).
  - A fallback_cheaper limit with no cheaper model for the task is a hard stop.
  - The 60 s cache MUST be shared between web workers (Redis, base.py CACHES). With a per-process
    cache (dev locmem) a save only flushes one process for up to 60 s.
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


def _cget(key):
    """Cache read that never raises: a cache error is a miss (the caller then reads the database)."""
    try:
        return cache.get(key)
    except Exception:
        logger.warning("ai_limits: cache read failed, reading the database", exc_info=True)
        return None


def _cset(key, value, ttl):
    try:
        cache.set(key, value, ttl)
    except Exception:
        logger.warning("ai_limits: cache write failed", exc_info=True)


def _cadd(key, value, ttl):
    """cache.add that never raises. A cache error counts as 'not set yet': the unique alert row dedupes."""
    try:
        return cache.add(key, value, ttl)
    except Exception:
        logger.warning("ai_limits: cache add failed", exc_info=True)
        return True


def _ver():
    try:
        cache.add(_VER_KEY, 1, None)
        return cache.get(_VER_KEY) or 1
    except Exception:
        return 1


def flush():
    """Drop cached limits, groups, usage sums and package lookups at once (a save calls this)."""
    try:
        cache.set(_VER_KEY, time.time_ns(), None)
    except Exception:
        logger.exception("ai_limits: cache flush failed; other workers may keep old limits for up to 60 s")


def _config():
    key = f"aicost:{_ver()}:cfg"
    cfg = _cget(key)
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
        _cset(key, cfg, TTL)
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
    hit = _cget(key)
    if hit is None:
        hit = _measure(lim, user_id, groups, start, end)
        _cset(key, hit, TTL)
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
        if not _cadd(mark, 1, 86400 * 2):
            return
        from django.db import IntegrityError

        from api.admin_ai.models import AILimitAlert

        try:
            _row, created = AILimitAlert.objects.get_or_create(
                floor=name, period_key=pkey, threshold=FLOOR_ALERT_PCT, subject=subject,
                defaults={"used": Decimal(used)},
            )
        except IntegrityError:  # another worker inserted the same row first: already fired
            created = False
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
    codes = _cget(key)
    if codes is None:
        from api.billing.models import UserPackage

        codes = sorted(
            set(
                UserPackage.objects.filter(user_id=user_id, status__in=("active", "grace"), starts_at__lte=now)
                .filter(Q(ends_at__isnull=True) | Q(ends_at__gt=now))
                .values_list("package__code", flat=True)
            )
        )
        _cset(key, codes, TTL)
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
    """Decide one call. Never raises. Cache errors fall back to the database (see module doc).

    If the database cannot be read either, the limit check fails open (call goes ahead), the error
    is logged and an admin alert is raised. The env floor in ai_budget.reserve_call is separate.
    """
    try:
        return _check(feature, now or timezone.now())
    except Exception as exc:
        logger.exception("ai_limits: cannot decide, call goes ahead (env floor still applies)")
        _engine_failed(exc)
        return Decision()


def _engine_failed(exc):
    """Critical admin notification: saved limits could not be read, so they are not enforced now."""
    try:
        from api.admin_ai.admin_notifications import notify_admins

        notify_admins(
            "critical", "ai_cost",
            "AI limits unreadable: only the env floor is enforced / تعذر قراءة حدود الذكاء الاصطناعي",
            f"The limits check failed ({type(exc).__name__}). Saved limits are not enforced until it recovers; "
            "the daily env caps still are. تعذرت قراءة الحدود المحفوظة، والحد اليومي الأساسي ما زال مفعلا.",
            dedup_key="ai_cost:engine_unreadable",
        )
    except Exception:
        logger.exception("ai_limits: could not raise the admin alert for the failed limits check")


def _still_staff(user_id):
    """Runtime check for an 'unlimited' override: the user must still be active staff."""
    from django.contrib.auth import get_user_model

    return get_user_model().objects.filter(pk=user_id, is_staff=True, is_active=True).exists()


def _task_of(feature):
    from services.ai_service import TaskType

    try:
        return TaskType(str(feature).split(":")[0]) if feature else None
    except ValueError:
        return None


def cheaper_for(feature, model_id=None):
    """The cheaper ModelConfig the router offers for this task, or None (then a fallback is a hard stop).

    model_id None means the router's own model for the task (used by the pre-check, before a model is chosen).
    """
    from services.ai_service import ModelRouter

    task = _task_of(feature)
    if model_id is None:
        if task is None:
            return None
        model_id = ModelRouter.get_model_for_task(task).model_id
    return ModelRouter.cheaper_model(task, model_id)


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
    if (
        user_id
        and any(
            x["level"] == "user" and x["target"] == str(user_id) and x["override_type"] == "unlimited"
            for x in cfg["limits"] if _scheduled(x, now)
        )
        and _still_staff(user_id)  # not staff any more: the override is ignored, normal limits apply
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
    if d.action == "fallback" and _task_of(task) is not None and cheaper_for(task) is None:
        return Decision("block", d.limit_id, d.level, d.reason)  # no cheaper model: hard stop
    return d if d.blocks else None


# ---- alerts -----------------------------------------------------------------------------------


def _fire_once(lim, pkey, threshold, used, pct, user_id):
    subject = str(user_id) if lim["level"] in ("user", "package") and user_id else ""
    mark = f"aicost:fired:{lim['pk']}:{pkey}:{threshold}:{subject}"
    if not _cadd(mark, 1, 86400 * 40):
        return  # already handled in this period
    try:
        from django.db import IntegrityError, transaction

        from api.admin_ai.models import AILimitAlert

        try:
            with transaction.atomic():
                _row, created = AILimitAlert.objects.get_or_create(
                    limit_id=lim["pk"], period_key=pkey, threshold=threshold, subject=subject,
                    defaults={"used": Decimal(str(round(used, 4)))},
                )
        except IntegrityError:  # a parallel call inserted the unique row first: already fired
            created = False
        if created:
            _deliver(lim, threshold, used, pct, subject, pkey)
    except Exception:
        logger.exception("ai_limits: alert not sent")
        try:
            cache.delete(mark)
        except Exception:
            logger.warning("ai_limits: cache delete failed", exc_info=True)


def _send_later(row_id):
    """Put the mail on the rq email queue. Nothing is sent inside the AI call.

    If the queue cannot be reached the row stays "queued" in the outbox (outbox.release_ready sends it).
    """
    try:
        from tasks.notification_tasks import email_queue

        from api.notifications import outbox

        email_queue().enqueue(outbox.release, row_id)
    except Exception:
        logger.exception("ai_limits: alert mail left queued in the outbox (rq not reachable)")


def _deliver(lim, threshold, used, pct, subject, pkey=""):
    """In-app (staff inbox and a notification per Super Admin) and mail through the P20 outbox.

    The mail is only stored (outbox.enqueue) and handed to the rq email queue; it is never sent
    inline, so the AI call does not wait for mail. The in-app rows are cheap and stay inline.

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
                _send_later(row.pk)
        except Exception:
            logger.exception("ai_limits: alert mail not sent")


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
