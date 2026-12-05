"""Model-level backstop for the publish quality gate (Course.save calls it).

Routes call services.quality_assurance_service.ensure_publishable, which marks the
instance as cleared. Course.save then lets the status change to "published" through.
Any save that sets "published" without that mark runs the gate here, or is refused
(PublishBlocked). QuerySet.update() never calls save(), so each .update() writer is
gated at its call site (see the RESULT file table).

Ways to skip the check (all explicit):
  * allow_ungated_publish(): a context manager, for tests, repair scripts and the
    staff-only seed commands (they create curated courses as published).
    loaddata (raw save, no Course.save) and bulk_create skip this guard. They are
    offline staff tools, listed in the RESULT grep table.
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
    from api.courses.models import Course

    # Remember if this save writes the status column, for the audit row in after_save.
    course._publish_status_in_save = False
    if course.status == "published" and (update_fields is None or "status" in update_fields):
        if course.pk is None:
            course._publish_status_in_save = True
        elif getattr(course, "_publish_override_audit", None):
            prior_status = Course.objects.filter(pk=course.pk).values_list("status", flat=True).first()
            course._publish_status_in_save = update_fields is not None or prior_status != "published"
    if course.status != "published":
        return
    if update_fields is not None and "status" not in update_fields:
        return
    if getattr(course, "_publish_cleared", False):
        return
    if _ungated.get() or getattr(settings, "COURSE_PUBLISH_GUARD_BYPASS", False):
        return
    from services.quality_assurance_service import ensure_publishable

    if course.pk is None:
        # A new row created as published has no cards yet, so the gate cannot pass it.
        # Create it as draft, or run staff-only seeds inside allow_ungated_publish().
        from services.quality_assurance_service import PublishBlocked

        raise PublishBlocked({
            "valid": False,
            "blocking_issues": ["A new course cannot be created as published. Create it as draft, then publish it."],
            "warnings": [],
        })
    prior = Course.objects.filter(pk=course.pk).values_list("status", flat=True).first()
    if prior == "published":
        return
    ensure_publishable(course)  # raises PublishBlocked; marks the instance cleared on success


def after_save(course):
    """Write the override audit row (after a successful save) and reset the marks."""
    pending = getattr(course, "_publish_override_audit", None)
    status_in_save = getattr(course, "_publish_status_in_save", False)
    course._publish_cleared = False
    course._publish_override_audit = None
    course._publish_status_in_save = False
    if pending and status_in_save:
        try:
            from django.db import transaction

            from api.core.audit import record

            actor, issues, request = pending
            with transaction.atomic():  # savepoint: a DB error here must not poison the outer transaction
                record(
                    actor, "publish_override", "Course",
                    object_id=course.pk, object_repr=course.title or "",
                    changes={"blocking_issues": issues}, request=request,
                )
        except Exception:
            # The publish already happened. A failed audit must never hide or undo it.
            logger.exception("Publish override audit failed for course %s", course.pk)
