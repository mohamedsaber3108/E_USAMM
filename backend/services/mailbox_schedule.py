"""P24-A3-T2: may this mailbox send right now? Pure function, no database.

schedule (GmailAccount.schedule JSON), every key optional. Empty means always open.
    timezone        default "Africa/Cairo". All clock rules use this zone.
    days            allowed weekdays, Monday=0 .. Sunday=6
    hours           {"start": "09:00", "end": "18:00"}  (end before start crosses midnight)
    dates           if present, only these local dates "YYYY-MM-DD"
    blackout_dates  local dates that never send
    quiet_hours     {"start": "22:00", "end": "07:00"}  never send inside this window

A bad schedule fails closed (no send), reason "bad_schedule".
Order of checks: global pause, paused_until, dates, days, hours, quiet hours.
"""
from datetime import datetime, time, timezone as dt_timezone
from zoneinfo import ZoneInfo

DEFAULT_TZ = "Africa/Cairo"


def _hm(text):
    h, m = str(text).split(":")
    return time(int(h), int(m))


def _in_window(now_t, start, end):
    if start == end:
        return False
    if start < end:
        return start <= now_t < end
    return now_t >= start or now_t < end  # crosses midnight


def evaluate(schedule, now, paused_until=None, global_pause=False):
    """Return (open, reason). reason is "" when open. `now` must be timezone-aware."""
    if global_pause:
        return False, "global_pause"
    if paused_until is not None and now < paused_until:
        return False, "paused"
    schedule = schedule or {}
    if not schedule:
        return True, ""
    try:
        local = now.astimezone(ZoneInfo(schedule.get("timezone") or DEFAULT_TZ))
        today = local.date().isoformat()
        if "dates" in schedule and today not in schedule["dates"]:
            return False, "date_not_allowed"
        if today in schedule.get("blackout_dates", []):
            return False, "blackout_date"
        if "days" in schedule and local.weekday() not in schedule["days"]:
            return False, "day_not_allowed"
        hours = schedule.get("hours")
        if hours and not _in_window(local.time(), _hm(hours["start"]), _hm(hours["end"])):
            return False, "outside_hours"
        quiet = schedule.get("quiet_hours")
        if quiet and _in_window(local.time(), _hm(quiet["start"]), _hm(quiet["end"])):
            return False, "quiet_hours"
    except Exception:
        return False, "bad_schedule"
    return True, ""


def quota_day(schedule, now):
    """The calendar day the daily quota counts in: the schedule zone (default Africa/Cairo)."""
    try:
        zone = ZoneInfo((schedule or {}).get("timezone") or DEFAULT_TZ)
    except Exception:
        zone = ZoneInfo(DEFAULT_TZ)
    return now.astimezone(zone).date()


def utc(*args):
    """Test helper: aware UTC datetime."""
    return datetime(*args, tzinfo=dt_timezone.utc)
