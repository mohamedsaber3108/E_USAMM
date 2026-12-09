"""P19-A5-T5: .ics calendar file (RFC 5545) for one cohort session. No dependency.

UID is stable per session, so a re-download updates the same calendar entry.
Times are UTC. TEXT values are escaped (backslash, semicolon, comma, newline) and
lines are folded at 75 octets with CRLF, as the RFC requires.
"""
from datetime import timedelta, timezone as dt_timezone

from django.utils import timezone

PRODID = "-//USAM//Programs//EN"


def escape_text(value):
    s = str(value or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return s.replace("\r\n", "\\n").replace("\r", "\\n").replace("\n", "\\n")


def fold(line):
    """Fold a content line to at most 75 octets per line, never inside a UTF-8 character."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts, cur, size = [], "", 0
    limit = 75
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > limit:
            parts.append(cur)
            cur, size, limit = "", 0, 74  # continuation lines start with one space
        cur += ch
        size += n
    parts.append(cur)
    return "\r\n ".join(parts)


def _utc(dt):
    return dt.astimezone(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def uid_for(session):
    return f"program-session-{session.pk}@usam"


def build_ics(session, lang="en", now=None):
    """Return the .ics text for a session that has a start time. Raises ValueError without one."""
    if session.starts_at is None:
        raise ValueError("session has no start time")
    now = now or timezone.now()
    end = session.starts_at + timedelta(minutes=session.duration_minutes or 60)
    title = session.title_for(lang)
    desc = session.description_for(lang)
    if session.join_url:
        desc = f"{desc}\n{session.join_url}" if desc else session.join_url
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:{PRODID}",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:{uid_for(session)}",
        f"DTSTAMP:{_utc(now)}",
        f"DTSTART:{_utc(session.starts_at)}",
        f"DTEND:{_utc(end)}",
        f"SUMMARY:{escape_text(title)}",
    ]
    if desc:
        lines.append(f"DESCRIPTION:{escape_text(desc)}")
    if session.location:
        lines.append(f"LOCATION:{escape_text(session.location)}")
    if session.join_url:
        lines.append(f"URL:{escape_text(session.join_url)}")
    lines.append(f"STATUS:{'CANCELLED' if session.is_cancelled else 'CONFIRMED'}")
    lines += ["END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(fold(x) for x in lines) + "\r\n"
