"""Automation engine for engagement email (P20-A3-T4).

An automation = trigger (who) + template (what) + send mode + ON/OFF + frequency cap.
The 6 seeds are created OFF. The engine never sends: it only stores mail with
outbox.enqueue, so the send mode, approvals, the allowlist block (needs
EMAIL_UNSUBSCRIBE_LIVE), opt-out and suppression all still apply at release time.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from . import mail_templates, outbox, suppression, unsubscribe
from .models import EmailAutomation, OutboxEmail

logger = logging.getLogger(__name__)

BATCH_LIMIT = 500


def _users():
    from api.users.models import User

    return User.objects.filter(is_active=True, profile__isnull=False).select_related("profile")


def _t_not_activated(min_days, max_days):
    def f(now):
        return _users().filter(
            date_joined__lte=now - timedelta(days=min_days),
            date_joined__gt=now - timedelta(days=max_days),
            profile__last_activity_date__isnull=True,
        )
    return f


def _t_inactive(min_days, max_days):
    def f(now):
        return _users().filter(
            last_login__lte=now - timedelta(days=min_days),
            last_login__gt=now - timedelta(days=max_days),
        )
    return f


def _t_streak(now):
    return _users().filter(
        profile__current_streak__gte=3,
        profile__last_activity_date__lte=(now - timedelta(days=1)).date(),
        profile__last_activity_date__gt=(now - timedelta(days=2)).date(),
    )


def _t_weekly(now):
    return _users().filter(last_login__gte=now - timedelta(days=90))


def _t_segment(definition):
    """Learners of a services.segments definition, as engine users (profile loaded)."""
    def f(now):
        from services import segments

        return _users().filter(pk__in=segments.build_queryset(definition, now).values("pk"))
    return f


def _t_at_risk_high(now):
    """Learners in the high band of the staff-set at-risk score. Nobody while OPS_AT_RISK_ENABLED is off."""
    from services import at_risk

    if not at_risk.enabled():
        return _users().none()
    return _users().filter(pk__in=at_risk.high_risk_user_ids(now))


TRIGGERS = {
    "inactive_3d": _t_inactive(3, 7),
    "near_completion": _t_segment({"kind": "near_completion", "min_progress": 80}),
    "completed_no_certificate": _t_segment({"kind": "completed_no_certificate"}),
    "at_risk_high": _t_at_risk_high,
    "not_activated_2d": _t_not_activated(2, 5),
    "not_activated_5d": _t_not_activated(5, 14),
    "inactive_7d": _t_inactive(7, 14),
    "inactive_14d": _t_inactive(14, 30),
    "streak_at_risk": _t_streak,
    "weekly": _t_weekly,
}


def skip_reason(user):
    """Why this user gets no engagement mail from the engine, or None. Same rules as main."""
    from .management.commands.resend_critical_emails import is_known_minor

    profile = getattr(user, "profile", None)
    if not user.is_active or profile is None:
        return "inactive"
    if is_known_minor(profile):
        return "known_minor"
    if not profile.email_notifications:
        return "unsubscribed"
    return None


def _context(user, now):
    base = str(getattr(settings, "EMAIL_UNSUBSCRIBE_BASE_URL", "")).rstrip("/")
    return {
        "first_name": user.first_name or "",
        "streak_days": user.profile.current_streak,
        "next_card_url": f"{base}/dashboard",
        "app_url": base,
    }


def run_automation(automation, now=None):
    """Store mail for every eligible user. Returns {'stored': n, 'skipped': {reason: n}}.

    Does nothing when the automation is OFF or the platform switch is off.
    """
    from api.core.models import PlatformSettings

    result = {"stored": 0, "skipped": {}}

    def skip(reason):
        result["skipped"][reason] = result["skipped"].get(reason, 0) + 1

    if not automation.enabled or not PlatformSettings.load().email_automation_enabled:
        result["skipped"]["off"] = 1
        return result
    trigger = TRIGGERS.get(automation.trigger)
    tpl = mail_templates.latest(automation.template_key)
    if trigger is None or tpl is None:
        result["skipped"]["no_trigger_or_template"] = 1
        return result
    now = now or timezone.now()
    cap = max(automation.frequency_cap_days, 1)
    bucket = int(now.timestamp() // (cap * 86400))
    # BATCH_LIMIT caps mails stored per run, not users scanned. Skipped users
    # (capped, suppressed, opted out) must not use up slots, or later users starve.
    # shortcut: scans all eligible users each run, move to a cursor if the list grows past ~100k.
    for user in trigger(now).order_by("pk").iterator(chunk_size=BATCH_LIMIT):
        if result["stored"] >= BATCH_LIMIT:
            break
        reason = skip_reason(user)
        if reason is None and unsubscribe.is_engagement(automation.category):
            if not unsubscribe.is_opted_in(user, automation.category):
                reason = "unsubscribed"
        if reason is None and suppression.is_suppressed(user.email):
            reason = "suppressed"
        if reason is None and OutboxEmail.objects.filter(
            user=user, idempotency_key__startswith=f"auto:{automation.key}:{user.pk}:",
            created_at__gte=now - timedelta(days=cap),
        ).exists():
            reason = "frequency_cap"
        if reason:
            skip(reason)
            continue
        lang = getattr(user.profile, "language", "en")
        subject, html, text = mail_templates.render(tpl, lang, _context(user, now))
        row = outbox.enqueue(
            user, automation.category, subject, html, text, mode=automation.send_mode,
            idempotency_key=f"auto:{automation.key}:{user.pk}:{bucket}",
        )
        if row is None:
            skip("mode_off")
        else:
            result["stored"] += 1
    return result


def run_all(now=None):
    """Run every ON automation. Returns {key: result}."""
    return {a.key: run_automation(a, now) for a in EmailAutomation.objects.filter(enabled=True)}
