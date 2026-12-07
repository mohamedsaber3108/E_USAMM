"""P05 limit seam: how many advisor consults a learner may make in one session.

Order: (1) the entitlement `sim.advisor_consults_per_session` when it is registered and
resolves to a number for the user (-1 = unlimited, 0 = none); (2) else the setting
SIM_V2_ADVISOR_LIMIT; (3) else DEFAULT_LIMIT. A bad setting value denies.
shortcut: the entitlement key is not in the registry seed yet, so step 1 answers "unknown"
until the owner adds it with the pricing decision; then no code change is needed.
"""
from django.conf import settings

DEFAULT_LIMIT = 3
ENTITLEMENT_KEY = 'sim.advisor_consults_per_session'


def _entitled(user):
    """The entitlement number for the user, or None when the key is unknown or denied."""
    from services import entitlements
    v = entitlements.value(user, ENTITLEMENT_KEY)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v


def limit_for(user):
    v = _entitled(user)
    if v is not None:
        return v
    limit = getattr(settings, 'SIM_V2_ADVISOR_LIMIT', DEFAULT_LIMIT)
    if isinstance(limit, bool) or not isinstance(limit, int):
        return 0
    return limit


def consume(user, session, used):
    """True when one more consult is allowed. `used` is how many this session already made."""
    return used < limit_for(user)  # unlimited is math.inf, always larger than used
