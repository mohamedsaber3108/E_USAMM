from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.utils import timezone
from django.core.cache import cache
from .models import Card, CardProgress, Course, CourseEnrollment, CourseRequest

import logging
import django_rq

logger = logging.getLogger(__name__)


def _emit_event(event_type, **kwargs):
    """Safely emit an engine event (no-op if engines not loaded)."""
    try:
        from api.core.engines.event_bus import EventBus
        EventBus.emit(event_type, event_type=event_type, **kwargs)
    except Exception:
        logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

# ============================================================================
# SIGNALS (for auto-updating calculated fields)
# ============================================================================


@receiver([post_save, post_delete], sender=Course)
def invalidate_course_cache(sender, instance, **kwargs):
    """Clear course catalog cache when any course is saved/deleted"""
    cache.delete_pattern("course_catalog:*") if hasattr(cache, 'delete_pattern') else cache.clear()


@receiver([post_save, post_delete], sender=Card)
def update_course_totals(sender, instance, **kwargs):
    """Auto-update course total_cards and total_points when cards change"""
    instance.course.calculate_totals()


@receiver(post_save, sender=CardProgress)
def update_enrollment_progress(sender, instance, created, **kwargs):
    """Auto-update enrollment progress when cards are revealed"""
    if instance.is_revealed:
        instance.enrollment.update_progress()
        _emit_event('card.completed', user=instance.enrollment.user, card=instance.card, course=instance.card.course)


# ============================================================================
# EMAIL AUTOMATION SIGNALS
# ============================================================================


@receiver(post_save, sender=CourseEnrollment)
def on_enrollment_change(sender, instance, created, **kwargs):
    """Send emails on enrollment creation and completion"""
    import django_rq
    from tasks.notification_tasks import (
        send_course_completion_email,
        create_notification,
    )

    if created:
        _emit_event('course.enrolled', user=instance.user, course=instance.course, enrollment=instance)
        queue = django_rq.get_queue("default")
        queue.enqueue(
            create_notification,
            user_id=instance.user_id,
            notif_type="enrollment",
            title=f"Enrolled in {instance.course.title}",
            body=f"You've started learning {instance.course.title}. Good luck!",
            action_url=f"/courses/{instance.course.slug}",
            related_type="course",
            related_id=instance.course_id,
        )

    elif instance.status == "completed":
        _emit_event('course.completed', user=instance.user, course=instance.course, enrollment=instance)
        django_rq.get_queue("email").enqueue(
            send_course_completion_email,
            user_id=instance.user_id,
            course_id=instance.course_id,
        )
        queue = django_rq.get_queue("default")
        queue.enqueue(
            create_notification,
            user_id=instance.user_id,
            notif_type="achievement",
            title=f"Completed {instance.course.title}!",
            body="Congratulations on finishing this course!",
            action_url=f"/courses/{instance.course.slug}",
            related_type="course",
            related_id=instance.course_id,
        )

        # Certificate generation now handled by CertificateEngine (listens to course.completed event)

        # Check if this completion finishes any CourseBundle for the user
        _check_course_bundle_completion(instance.user, instance.course)


def _check_course_bundle_completion(user, course):
    """Check if completing this course finishes any active CourseBundle."""
    try:
        from .models import CourseBundle
        bundles = CourseBundle.objects.filter(
            user=user, is_active=True, courses=course,
        )
        for bundle in bundles:
            bundle.check_completion()
    except Exception as e:
        logger.debug(f"CourseBundle completion check skipped: {e}")


@receiver(post_save, sender=CourseRequest)
def on_course_request_created(sender, instance, created, **kwargs):
    """
    Handle automatic course generation when a new CourseRequest is created.

    Respects per-request generation_mode override:
      - "manual"    → always skip auto-generation (admin must approve)
      - "automatic" → always attempt auto-generation
      - "inherit"   → defer to PlatformSettings.course_generation_mode

    Auto-approve criteria: priority='critical' OR demand_count >= threshold.
    """
    if not created:
        return

    from api.core.models import PlatformSettings
    from tasks.course_generation_tasks import generate_course_from_request

    settings = PlatformSettings.load()

    # Resolve effective mode: per-request override or platform-wide
    effective_mode = instance.generation_mode
    if effective_mode == 'inherit':
        effective_mode = settings.course_generation_mode

    if effective_mode != 'automatic':
        logger.debug(
            f"CourseRequest #{instance.id} effective mode is '{effective_mode}', "
            f"skipping auto-generation"
        )
        return

    should_auto_approve = (
        instance.priority == 'critical' or
        instance.demand_count >= settings.auto_generate_threshold
    )

    if not should_auto_approve:
        logger.debug(
            f"CourseRequest #{instance.id} does not meet auto-approval criteria "
            f"(priority={instance.priority}, demand_count={instance.demand_count}, "
            f"threshold={settings.auto_generate_threshold})"
        )
        return

    logger.info(
        f"Auto-approving CourseRequest #{instance.id}: '{instance.title}' "
        f"(priority={instance.priority}, demand_count={instance.demand_count})"
    )

    instance.approve(auto=True)

    queue = django_rq.get_queue("default")
    queue.enqueue(
        generate_course_from_request,
        instance.id,
        None,
    )

    logger.info(f"CourseRequest #{instance.id} queued for automatic generation")


@receiver(post_save, sender=CourseRequest)
def on_course_request_status_change(sender, instance, created, **kwargs):
    """Notify requester when their course request status changes"""
    import django_rq
    from tasks.notification_tasks import create_notification

    if created or not instance.requested_by:
        return

    queue = django_rq.get_queue("default")
    status = instance.status

    if status == "approved":
        queue.enqueue(
            create_notification,
            user_id=instance.requested_by_id,
            notif_type="course_request",
            title="Your course request was approved!",
            body=f'"{instance.title}" has been approved and will be generated soon.',
            action_url="",
            related_type="course_request",
            related_id=instance.id,
        )
    elif status == "generated":
        course_slug = instance.generated_course.slug if instance.generated_course else ""
        queue.enqueue(
            create_notification,
            user_id=instance.requested_by_id,
            notif_type="course_request",
            title="Your requested course is ready!",
            body=f'"{instance.title}" has been generated and is available.',
            action_url=f"/courses/{course_slug}" if course_slug else "",
            related_type="course_request",
            related_id=instance.id,
        )
    elif status == "published":
        course_slug = instance.generated_course.slug if instance.generated_course else ""
        queue.enqueue(
            create_notification,
            user_id=instance.requested_by_id,
            notif_type="course_request",
            title="Your requested course is now live!",
            body=f'"{instance.title}" is published. Start learning!',
            action_url=f"/courses/{course_slug}" if course_slug else "",
            related_type="course_request",
            related_id=instance.id,
        )
    elif status == "rejected":
        queue.enqueue(
            create_notification,
            user_id=instance.requested_by_id,
            notif_type="course_request",
            title="Course request update",
            body=f'"{instance.title}" was not approved at this time.',
            action_url="",
            related_type="course_request",
            related_id=instance.id,
        )
