"""P05 limit seam: how many advisor consults a learner may make in one session.

Denies by default. A plan or setting opens it later: SIM_V2_ADVISOR_LIMIT is the
number of consults allowed per session (0 or missing = none).
shortcut: one flat per-session number from settings; swap this function for the
entitlements service when pricing is decided (owner input).
"""
from django.conf import settings


def consume(user, session, used):
    """True when one more consult is allowed. `used` is how many this session already made."""
    limit = getattr(settings, 'SIM_V2_ADVISOR_LIMIT', 0)
    if isinstance(limit, bool) or not isinstance(limit, int):
        return False
    return used < limit
