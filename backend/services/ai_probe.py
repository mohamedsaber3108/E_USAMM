"""
AI health probe: one cheap real AI call, recorded as pass/fail with latency.

Runs from the `ai_probe` management command (cron) or the rq task `run_ai_probe`.
Cost is bounded by settings.AI_PROBE_DAILY_MAX real calls per UTC day. The prompt is
fixed and has no user data. The result is kept in the cache, read by the admin health view.

shortcut: the daily counter and the last result live in the cache, so a cache flush
resets the day's count (it can then exceed the cap once). Move to a model if that matters.
"""

import logging
import os
import time

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

logger = logging.getLogger(__name__)

LAST_KEY = "ai_probe:last"
COUNT_KEY_PREFIX = "ai_probe:count:"
PROBE_PROMPT = "Reply with the single word: ok"
_DAY_SECONDS = 26 * 3600
_LAST_SECONDS = 7 * 24 * 3600


def _count_key():
    return COUNT_KEY_PREFIX + timezone.now().strftime("%Y%m%d")


def _reserve_call():
    """Count one call against today's cap. False when the cap is reached."""
    cap = getattr(settings, "AI_PROBE_DAILY_MAX", 288)
    if cap <= 0:
        return False
    key = _count_key()
    cache.add(key, 0, _DAY_SECONDS)
    try:
        used = cache.incr(key)
    except ValueError:  # key expired between add and incr
        cache.set(key, 1, _DAY_SECONDS)
        used = 1
    return used <= cap


def get_last_probe():
    """Last recorded result, or None when the probe has never run."""
    return cache.get(LAST_KEY)


def run_probe():
    """Run one probe. Returns the recorded result dict.

    status: "pass" | "fail" | "capped" (daily cap reached, no call made)
            | "skipped" (no AI key configured, dry run, no call made)
    """
    now = timezone.now().isoformat()
    if not os.environ.get("AWS_ACCESS_KEY_ID"):
        result = {"status": "skipped", "ok": None, "latency_ms": None, "at": now,
                  "detail": "no AI key configured (dry run)"}
    elif not _reserve_call():
        result = {"status": "capped", "ok": None, "latency_ms": None, "at": now,
                  "detail": "daily probe cap reached"}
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
