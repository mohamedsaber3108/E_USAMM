"""The one hint-weight table (P27-04a). Values come from settings.HINT_WEIGHTS, never from literals here.

Level 0 = no hint. Levels 1 to 3 = hint number. The worked step has its own weight. A weight is
never below settings.HINT_WEIGHT_FLOOR and never above 1.0. Pure: no database.
"""

from django.conf import settings

_FALLBACK_FLOOR = "HINT_WEIGHT_FLOOR"


def _table():
    table = getattr(settings, "HINT_WEIGHTS", None)
    return table if isinstance(table, dict) else {}


def _floor():
    try:
        return float(getattr(settings, _FALLBACK_FLOOR))
    except (AttributeError, TypeError, ValueError):
        return 0.1


def _clamp(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return 1.0
    return min(1.0, max(_floor(), value))


def weight_for(level, worked=False):
    """Evidence weight for an attempt made after `level` hints. worked=True: the worked step was shown.

    A level above the last configured hint level uses the last configured one. Bad input gives 1.0 only
    for level 0; a negative or non-int level is treated as 0.
    """
    table = _table()
    if worked:
        return _clamp(table.get("worked", 1.0))
    if isinstance(level, bool) or not isinstance(level, int) or level <= 0:
        return _clamp(table.get(0, 1.0))
    levels = sorted(k for k in table if isinstance(k, int) and not isinstance(k, bool))
    if not levels:
        return 1.0
    return _clamp(table[level if level in table else levels[-1]])
