"""
AI health probe: one cheap real AI call, recorded as pass/fail with latency.

Runs from the `ai_probe` management command (cron, see CRONJOBS) or the rq task `run_ai_probe`.
Cost is bounded by settings.AI_PROBE_DAILY_MAX real calls per UTC day. The count is kept in the
database (AIProbeDay), so a cache flush cannot reset it. When the count cannot be read or
updated, no call is made (fail closed). The prompt is fixed and has no user data.

The last REAL result (pass or fail) is kept in the cache. A run that made no call (capped or
skipped) is stored apart, and never overwrites the last real result.
"""

import logging
import os
import time

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import F
from django.utils import timezone

logger = logging.getLogger(__name__)

LAST_KEY = "ai_probe:last"
LAST_SKIP_KEY = "ai_probe:last_skip"
PROBE_PROMPT = "Reply with the single word: ok"
_LAST_SECONDS = 7 * 24 * 3600


def ai_configured():
    """True when the AI service can really call a model.

    True when both explicit AWS env keys are set, or when boto3 can resolve credentials from
    its default chain (for example an instance role). Nothing from the credentials is read out.
    """
    if os.environ.get("AWS_ACCESS_KEY_ID") and os.environ.get("AWS_SECRET_ACCESS_KEY"):
        return True
    try:
        import boto3

        return boto3.Session().get_credentials() is not None
    except Exception:
        return False


def _reserve_call():
    """Count one call against today's cap in the database.

    Returns True (reserved), False (cap reached) or None (count unknown: do not call).
    """
    cap = getattr(settings, "AI_PROBE_DAILY_MAX", 288)
    if cap <= 0:
        return False
    from api.admin_ai.models import AIProbeDay

    try:
        with transaction.atomic():
            day = timezone.now().date()
            AIProbeDay.objects.get_or_create(day=day)
            updated = AIProbeDay.objects.filter(day=day, calls__lt=cap).update(calls=F("calls") + 1)
        return updated == 1
    except Exception:
        logger.exception("ai_probe: cannot read the daily count, no call made")
        return None


def get_last_probe():
    """Last real result (pass or fail), or None when the probe never made a call."""
    return cache.get(LAST_KEY)


def get_last_skip():
    """Last run that made no call (capped or skipped), or None."""
    return cache.get(LAST_SKIP_KEY)


def _skip(status, detail, now):
    result = {"status": status, "ok": None, "latency_ms": None, "at": now, "detail": detail}
    cache.set(LAST_SKIP_KEY, result, _LAST_SECONDS)
    return result


def run_probe():
    """Run one probe. Returns the result dict of this run.

    status: "pass" | "fail" (a real call was made; stored as the last result)
            | "capped" (daily cap reached or count unknown, no call made)
            | "skipped" (no AI key configured, dry run, no call made)
    """
    now = timezone.now().isoformat()
    if not ai_configured():
        result = _skip("skipped", "no AI key configured (dry run)", now)
    else:
        reserved = _reserve_call()
        if reserved is None:
            result = _skip("capped", "daily count unavailable, no call made", now)
        elif not reserved:
            result = _skip("capped", "daily probe cap reached", now)
        else:
            from services.ai_service import get_ai_service

            start = time.monotonic()
            try:
                reply = get_ai_service().generate_text(PROBE_PROMPT, max_tokens=5, temperature=0.0)
                ok = bool(reply and reply.strip())
                detail = "" if ok else "empty reply"
            except Exception as exc:  # never raise out of a cron job
                ok, detail = False, type(exc).__name__
            result = {"status": "pass" if ok else "fail", "ok": ok,
                      "latency_ms": int((time.monotonic() - start) * 1000), "at": now, "detail": detail}
            cache.set(LAST_KEY, result, _LAST_SECONDS)
    logger.info("ai_probe status=%s latency_ms=%s", result["status"], result["latency_ms"])
    return result


def run_ai_probe():
    """rq / scheduler entry point."""
    return run_probe()
