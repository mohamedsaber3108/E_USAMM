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


def _entitled(user, key=ENTITLEMENT_KEY):
    """The entitlement number for the user, or None when the key is unknown or denied."""
    from services import entitlements
    v = entitlements.value(user, key)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v


def limit_for(user, key=ENTITLEMENT_KEY, setting='SIM_V2_ADVISOR_LIMIT', default=DEFAULT_LIMIT):
    v = _entitled(user, key)
    if v is not None:
        return v
    limit = getattr(settings, setting, default)
    if isinstance(limit, bool) or not isinstance(limit, int):
        return 0
    return limit


# What-if forecasts per session (P05 T9). Same order: entitlement, setting, default.
FORECAST_KEY = 'sim.forecasts_per_session'
FORECAST_DEFAULT = 5


def forecast_limit_for(user):
    return limit_for(user, FORECAST_KEY, 'SIM_V2_FORECAST_LIMIT', FORECAST_DEFAULT)


def consume_forecast(user, session, used):
    return used < forecast_limit_for(user)


RUNS_KEY = 'sim.runs_per_day'


def enforce_run_start(user):
    """P13B-S2-T03: one entitlement call when a NEW simulation run starts (legacy, dynamic, v2).

    Flag entitlements.enforce off (default): does nothing. On: counts one run for the Cairo day
    and raises EntitlementDenied (HTTP 402) when not granted or the daily limit is used up.
    A resumed session is not a new run, so callers do not call this for it.
    """
    import uuid
    from services import entitlements
    return entitlements.enforce(user, RUNS_KEY, units=1, idempotency_key=f'sim-start:{uuid.uuid4().hex}')


def consume(user, session, used):
    """True when one more consult is allowed. `used` is how many this session already made."""
    return used < limit_for(user)  # unlimited is math.inf, always larger than used
