"""Model-level backstop for the publish quality gate (Course.save calls it).

Routes call services.quality_assurance_service.ensure_publishable, which marks the
instance as cleared. Course.save then lets the status change to "published" through.
Any save that sets "published" without that mark runs the gate here, or is refused
(PublishBlocked). QuerySet.update() never calls save(), so each .update() writer is
gated at its call site (see the RESULT file table).

Ways to skip the check (all explicit):
  * allow_ungated_publish(): a context manager, for tests and repair scripts.
  * settings.COURSE_PUBLISH_GUARD_BYPASS: False by default. base.py sets it True
    only when the process is `manage.py test`, so old fixtures that create
    published courses keep working. Tests of the guard turn it off with
    override_settings(COURSE_PUBLISH_GUARD_BYPASS=False). Production never sets it.

Override rights: superuser, or a member of the Django Group named by
OVERRIDE_GROUP (an admin creates the group by hand, no migration needed).
Later, a real Meta permission on Course can replace the group.
"""
import contextvars
import logging
from contextlib import contextmanager

from django.conf import settings

logger = logging.getLogger(__name__)

OVERRIDE_GROUP = "publish_gate_override"

_ungated = contextvars.ContextVar("course_publish_ungated", default=False)


@contextmanager
def allow_ungated_publish():
    token = _ungated.set(True)
    try:
        yield
    finally:
        _ungated.reset(token)


def can_override_publish_gate(actor) -> bool:
    """Superuser, or an active user in the OVERRIDE_GROUP group. Plain is_staff is not enough."""
    if actor is None or not getattr(actor, "is_active", False):
        return False
    if getattr(actor, "is_superuser", False):
        return True
    groups = getattr(actor, "groups", None)
    return bool(groups is not None and groups.filter(name=OVERRIDE_GROUP).exists())


def mark_cleared(course, actor=None, issues=None, request=None):
    """Called by ensure_publishable when the course may go live."""
    course._publish_cleared = True
    if issues is not None:
        # The audit row is written by after_save, once the save succeeded.
        course._publish_override_audit = (actor, [str(i) for i in issues][:20], request)


def before_save(course, update_fields=None):
    """Refuse (PublishBlocked) a not-cleared change of an existing course to published."""
    if course.status != "published":
        return
    if update_fields is not None and "status" not in update_fields:
        return
    if getattr(course, "_publish_cleared", False):
        return
    if _ungated.get() or getattr(settings, "COURSE_PUBLISH_GUARD_BYPASS", False):
        return
    from api.courses.models import Course
    from services.quality_assurance_service import ensure_publishable

    if course.pk is None:
        # shortcut: creating a row as published is not guarded. About 60 operator-run seed
        # commands do it with curated content, and the two AI generators now force draft.
        # Guard it too once the seeds create as draft, or run inside allow_ungated_publish().
        return
    prior = Course.objects.filter(pk=course.pk).values_list("status", flat=True).first()
    if prior == "published":
        return
    ensure_publishable(course)  # raises PublishBlocked; marks the instance cleared on success


def after_save(course):
    """Write the override audit row (after a successful save) and reset the marks."""
    pending = getattr(course, "_publish_override_audit", None)
    course._publish_cleared = False
    course._publish_override_audit = None
    if pending:
        from api.core.audit import record

        actor, issues, request = pending
        record(
            actor, "publish_override", "Course",
            object_id=course.pk, object_repr=course.title or "",
            changes={"blocking_issues": issues}, request=request,
        )
