"""P19-A5-T3/T4: the 11 cohort mail automations, on top of the P20 outbox.

P20 owns sending. This module only decides WHO gets WHICH template and stores the mail with
outbox.enqueue. It never sends and builds no mailer. The outbox, the P20 block
(EMAIL_REMINDERS_MARKETING_BLOCKED + EMAIL_UNSUBSCRIBE_LIVE), approvals and suppression still
apply when the mail is released.

Everything is OFF by default: the flag PROGRAMS_AUTOMATIONS_ENABLED, the platform switch
email_automation_enabled, and one CohortAutomation row per cohort and key (missing row = OFF).

Not built (no data model exists in programs yet): assignment released, deadline -24 h,
assignment missed, graded + feedback. They need an assignments model first.
"""
import logging
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from api.notifications import automations as p20_automations
from api.notifications import mail_templates as p20_templates
from api.notifications import outbox, suppression, unsubscribe
from api.notifications.models import OutboxEmail

from .flags import automations_enabled
from .ics import safe_http_url
from .models import (
    Cohort,
    CohortAutomation,
    CohortSignup,
    ProgramCertificate,
    ProgramEnrollment,
    ProgramMaterial,
    ProgramSession,
    SessionAttendance,
    SessionSurvey,
)

logger = logging.getLogger(__name__)

BATCH_LIMIT = 500
CAIRO = ZoneInfo("Africa/Cairo")
QUIET_FROM, QUIET_TO = 22, 8  # no program mail between 22:00 and 08:00 Cairo time
AUTO_AFTER = 5  # "auto" opens only after this many mails of the automation were approved and sent
PROGRAM, REENGAGE = "program", "reengagement"

# key -> (template key, send category, allowed to be auto, ignores quiet hours)
# The per-run limit is BATCH_LIMIT; repeat mail is stopped by the per-event idempotency key.
CATALOG = {
    "invited_48h": ("program_invited_reminder", PROGRAM, False, False),
    "invited_5d": ("program_invited_reminder", PROGRAM, False, False),
    "session_tomorrow": ("program_session_tomorrow", PROGRAM, True, False),
    "session_1h": ("program_session_reminder", PROGRAM, True, True),
    "material_released": ("program_material_released", PROGRAM, True, False),
    "absent": ("program_session_missed", PROGRAM, False, False),
    "inactive_7d": ("program_inactive", REENGAGE, False, False),
    "certificate_issued": ("program_certificate_issued", PROGRAM, True, False),
    "post_session_survey": ("program_survey", PROGRAM, False, False),
    "cohort_welcome": ("program_cohort_welcome", PROGRAM, True, False),
    "cohort_complete": ("program_cohort_complete", PROGRAM, False, False),
}
KEYS = tuple(CATALOG)


def in_quiet_hours(now):
    h = now.astimezone(CAIRO).hour
    return h >= QUIET_FROM or h < QUIET_TO


def effective_mode(cohort, key, requested):
    """The send mode that really applies (T4).

    The outbox already turns "auto" into approve_each for money, dispute, complaint, legal and
    sponsor categories, and an unknown mode into draft. On top: "auto" is only for transactional
    keys (not engagement), and only after AUTO_AFTER mails of this cohort and key were sent.
    """
    _tpl, category, auto_ok, _quiet = CATALOG[key]
    mode = outbox.resolve_mode(category, requested)
    if mode == "auto":
        sent = OutboxEmail.objects.filter(
            idempotency_key__startswith=f"cohort:{cohort.pk}:{key}:", status="sent"
        ).count()
        if not auto_ok or unsubscribe.is_engagement(category) or sent < AUTO_AFTER:
            mode = "approve_each"
    return mode


def _app_url():
    return str(getattr(settings, "EMAIL_UNSUBSCRIBE_BASE_URL", "")).rstrip("/")


def _learners(cohort):
    return ProgramEnrollment.objects.filter(
        cohort=cohort, status=ProgramEnrollment.STATUS_ACTIVE, user__is_active=True
    ).select_related("user", "user__profile")


def _live_sessions(cohort):
    return ProgramSession.objects.filter(cohort=cohort, is_published=True, is_cancelled=False, starts_at__isnull=False)


def _end(s):
    return s.starts_at + timedelta(minutes=s.duration_minutes or 60)


def _session_ctx(s, lang):
    base = _app_url()
    return {
        "session_title": s.title_for(lang),
        "session_time": s.starts_at.astimezone(CAIRO).strftime("%Y-%m-%d %H:%M (Cairo)"),
        "join_url": safe_http_url(s.join_url) or base,
        "ics_url": f"{base}/api/v1/programs/sessions/{s.pk}/ics/",
    }


# Each finder returns a list of (user, event id, extra context fn(lang) or None).

def _find_invited(min_days, max_days):
    def f(cohort, now):
        qs = CohortSignup.objects.filter(
            cohort=cohort, status=CohortSignup.STATUS_INVITED, user__is_active=True,
            created_at__lte=now - timedelta(days=min_days), created_at__gt=now - timedelta(days=max_days),
        ).select_related("user", "user__profile")
        return [(r.user, f"s{r.pk}", None) for r in qs]
    return f


def _find_session_window(lo, hi):
    def f(cohort, now):
        out = []
        for s in _live_sessions(cohort).filter(starts_at__gt=now + lo, starts_at__lte=now + hi):
            ctx = (lambda lang, s=s: _session_ctx(s, lang))
            out += [(e.user, f"x{s.pk}", ctx) for e in _learners(cohort)]
        return out
    return f


def _find_material(cohort, now):
    out = []
    mats = ProgramMaterial.objects.filter(
        program_id=cohort.program_id, visibility__in=ProgramMaterial.LEARNER_VISIBLE,
    ).filter(Q(cohort=cohort) | Q(cohort__isnull=True)).select_related("release_session")
    for m in mats:
        rs = m.release_session
        if (rs is not None and rs.is_cancelled) or not m.is_released(now):
            continue
        moment = max([t for t in (m.release_at, rs.starts_at if rs else None) if t] or [m.created_at])
        if moment <= now - timedelta(days=3):
            continue  # released long ago: no mail now
        ctx = (lambda lang, m=m: {"material_title": (m.title_ar if lang == "ar" and m.title_ar else m.title_en)})
        out += [(e.user, f"m{m.pk}", ctx) for e in _learners(cohort)]
    return out


def _ended_sessions(cohort, now, days):
    return [s for s in _live_sessions(cohort).filter(starts_at__gt=now - timedelta(days=days + 1)) if now - timedelta(days=days) < _end(s) <= now]


def _find_absent(cohort, now):
    out = []
    for s in _ended_sessions(cohort, now, 2):
        marks = {a.user_id: a.status for a in s.attendance.all()}
        taken = SessionAttendance.STATUS_PRESENT in marks.values()
        ctx = (lambda lang, s=s: {"session_title": s.title_for(lang)})
        for e in _learners(cohort):
            st = marks.get(e.user_id)
            if st == SessionAttendance.STATUS_ABSENT or (st is None and taken):
                out.append((e.user, f"x{s.pk}", ctx))
    return out


def _find_survey(cohort, now):
    out = []
    for s in _ended_sessions(cohort, now, 2):
        done = set(SessionSurvey.objects.filter(session=s).values_list("user_id", flat=True))
        ctx = (lambda lang, s=s: {"session_title": s.title_for(lang)})
        present = s.attendance.filter(status=SessionAttendance.STATUS_PRESENT).select_related("user", "user__profile")
        out += [(a.user, f"x{s.pk}", ctx) for a in present if a.user_id not in done and a.user.is_active]
    return out


def _find_inactive(cohort, now):
    bucket = int(now.timestamp() // (7 * 86400))
    return [
        (e.user, f"w{bucket}", None) for e in _learners(cohort)
        if e.user.last_login and now - timedelta(days=30) < e.user.last_login <= now - timedelta(days=7)
    ]


def _find_certificates(cohort, now):
    qs = ProgramCertificate.objects.filter(
        cohort=cohort, is_revoked=False, issued_at__gt=now - timedelta(days=7), user__is_active=True
    ).select_related("user", "user__profile")
    return [(c.user, f"c{c.pk}", None) for c in qs]


def _find_welcome(cohort, now):
    return [(e.user, f"e{e.pk}", None) for e in _learners(cohort).filter(enrolled_at__gt=now - timedelta(days=2))]


def _find_complete(cohort, now):
    qs = ProgramEnrollment.objects.filter(
        cohort=cohort, status=ProgramEnrollment.STATUS_COMPLETED, completed_at__gt=now - timedelta(days=7),
        user__is_active=True,
    ).select_related("user", "user__profile")
    return [(e.user, f"e{e.pk}", None) for e in qs]


FINDERS = {
    "invited_48h": _find_invited(2, 5),
    "invited_5d": _find_invited(5, 14),
    "session_tomorrow": _find_session_window(timedelta(hours=12), timedelta(hours=30)),
    "session_1h": _find_session_window(timedelta(0), timedelta(minutes=75)),
    "material_released": _find_material,
    "absent": _find_absent,
    "inactive_7d": _find_inactive,
    "certificate_issued": _find_certificates,
    "post_session_survey": _find_survey,
    "cohort_welcome": _find_welcome,
    "cohort_complete": _find_complete,
}
assert set(FINDERS) == set(CATALOG)


def void_cancelled_session_mail(cohort):
    """A session cancelled after its mail was stored: cancel the mail that has not gone out."""
    ids = list(ProgramSession.objects.filter(cohort=cohort, is_cancelled=True).values_list("pk", flat=True))
    n = 0
    for key in ("session_tomorrow", "session_1h", "absent", "post_session_survey"):
        for sid in ids:
            n += OutboxEmail.objects.filter(
                idempotency_key__startswith=f"cohort:{cohort.pk}:{key}:", idempotency_key__endswith=f":x{sid}",
                status__in=("draft", "pending_approval", "queued"),
            ).update(status="cancelled")
    return n


def release_guard(row):
    """P20 release hook: a reason text when this cohort mail must not go out now, else None.

    Checked at release, so turning a switch OFF stops mail that was stored while it was ON.
    """
    from api.core.models import PlatformSettings

    parts = (row.idempotency_key or "").split(":")
    if len(parts) < 5 or parts[0] != "cohort":
        return None
    if not automations_enabled():
        return "PROGRAMS_AUTOMATIONS_ENABLED is off"
    if not PlatformSettings.load().email_automation_enabled:
        return "email_automation_enabled is off"
    if not CohortAutomation.objects.filter(cohort_id=parts[1], key=parts[2], enabled=True).exists():
        return "cohort automation is off"
    return None


outbox.RELEASE_GUARDS.append(release_guard)


def system_requester():
    """Who owns approval requests made by the scheduled run: the oldest active superuser (or None).

    Another staff member must approve (nobody approves their own request).
    """
    from django.contrib.auth import get_user_model

    return get_user_model().objects.filter(is_active=True, is_superuser=True).order_by("pk").first()


def run_cohort_automation(auto, now=None, requested_by=None):
    """Store mail for one CohortAutomation row. Returns {'stored': n, 'skipped': {reason: n}}.

    approve_each mail opens its P20 approval request at once (requested_by, else system_requester).
    """
    from api.core.models import PlatformSettings

    result = {"stored": 0, "skipped": {}}

    def skip(reason):
        result["skipped"][reason] = result["skipped"].get(reason, 0) + 1

    now = now or timezone.now()
    cohort = auto.cohort
    if not (auto.enabled and automations_enabled() and PlatformSettings.load().email_automation_enabled):
        skip("off")
        return result
    if auto.key not in CATALOG or cohort.status not in Cohort.JOINABLE + (Cohort.STATUS_COMPLETED,):
        skip("not_runnable")
        return result
    tpl_key, category, _auto_ok, ignores_quiet = CATALOG[auto.key]
    void_cancelled_session_mail(cohort)
    if in_quiet_hours(now) and not ignores_quiet:
        skip("quiet_hours")
        return result
    tpl = p20_templates.latest(tpl_key)
    if tpl is None:
        skip("no_template")
        return result
    mode = effective_mode(cohort, auto.key, auto.send_mode)
    requester = (requested_by or system_requester()) if mode == "approve_each" else None
    program = cohort.program
    seen = set()
    for user, event, extra in FINDERS[auto.key](cohort, now):
        if result["stored"] >= BATCH_LIMIT:
            break
        if (user.pk, event) in seen:
            continue
        seen.add((user.pk, event))
        reason = p20_automations.skip_reason(user)
        if reason is None and unsubscribe.is_engagement(category) and not unsubscribe.is_opted_in(user, category):
            reason = "unsubscribed"
        if reason is None and suppression.is_suppressed(user.email):
            reason = "suppressed"
        key = f"cohort:{cohort.pk}:{auto.key}:{user.pk}:{event}"
        if reason is None and OutboxEmail.objects.filter(idempotency_key=key).exists():
            reason = "already_stored"
        if reason:
            skip(reason)
            continue
        lang = getattr(user.profile, "language", "en")
        ctx = {
            "first_name": user.first_name or "", "app_url": _app_url(), "cohort_name": cohort.name,
            "program_title": program.title_ar if lang == "ar" and program.title_ar else program.title_en,
        }
        if extra:
            ctx.update(extra(lang))
        subject, html, text = p20_templates.render(tpl, lang, ctx)
        row = outbox.enqueue(
            user, category, subject, html, text, mode=mode,
            idempotency_key=key, requested_by=requester,
        )
        if row is None:
            skip("mode_off")
        else:
            result["stored"] += 1
    return result


def run_all(now=None):
    """Run every ON cohort automation. Returns {'<cohort>/<key>': result}."""
    if not automations_enabled():
        return {}
    rows = CohortAutomation.objects.filter(enabled=True).select_related("cohort", "cohort__program")
    return {f"{a.cohort_id}/{a.key}": run_cohort_automation(a, now) for a in rows}
