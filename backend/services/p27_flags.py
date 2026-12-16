"""P27 flag readers. Fail closed: only an exact True counts (same rule as api/practice/flags.py).

Merging code never turns a flag on. See ADR-P27-001 and plan section 11.
"""

from django.conf import settings

P27_FLAGS = (
    "REVIEW_QUEUE_ENABLED",
    "BKT_SHADOW_ENABLED",
    "BKT_GATING_ENABLED",
    "HINT_LADDERS_ENABLED",
    "DOER_KPI_ENABLED",
    "MASAR_TUTOR_PEDAGOGY_ENABLED",
    "H5P_EMBED_ENABLED",
    "INK_STORY_ENABLED",
    "LIA_IMPORT_ENABLED",
    "LEARNING_GAIN_ENABLED",
    "EXPERIMENTS_ENABLED",
)

HINT_WEIGHT_MODES = ("off", "shadow", "live")


def flag_on(name):
    """True only when settings.<name> is exactly True. Unknown names are off."""
    return name in P27_FLAGS and getattr(settings, name, False) is True


def hint_weights_mode():
    """"off", "shadow" or "live". Anything else (typo, None, wrong case, wrong type) is "off"."""
    mode = getattr(settings, "HINT_WEIGHTS_MODE", "off")
    return mode if isinstance(mode, str) and mode in HINT_WEIGHT_MODES else "off"


def bkt_gating_effective():
    """Gating reads p_known only when BOTH the shadow and the gating flags are on."""
    return flag_on("BKT_SHADOW_ENABLED") and flag_on("BKT_GATING_ENABLED")


def review_queue_allowed(user, course):
    """Flag on AND the course slug is in REVIEW_QUEUE_COURSES (or the list holds "*").

    Flag on with an empty list means nobody. A missing user or course, or a list of the wrong
    type, is denied. `course` is an object with a slug, or the slug itself.
    """
    if not flag_on("REVIEW_QUEUE_ENABLED"):
        return False
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    slug = course if isinstance(course, str) else getattr(course, "slug", None)
    if not isinstance(slug, str) or not slug:
        return False
    courses = getattr(settings, "REVIEW_QUEUE_COURSES", [])
    if isinstance(courses, str):
        courses = [courses]
    if not isinstance(courses, (list, tuple, set, frozenset)):
        return False
    return "*" in courses or slug in courses
