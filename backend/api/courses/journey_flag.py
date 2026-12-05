"""P01 Learning Journey gate. See docs/decisions/ADR-P01-002-journey-feature-flag.md."""

from django.conf import settings


def journey_enabled(course) -> bool:
    """True only when the flag is on AND the course uses structure_version 2."""
    return bool(getattr(settings, "JOURNEY_V2_ENABLED", False)) and course.structure_version == 2
