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
        pass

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
        queue = django_rq.get_queue("default")
        queue.enqueue(
            send_course_completion_email,
            user_id=instance.user_id,
            course_id=instance.course_id,
        )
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

        # Auto-generate certificate on course completion
        try:
            from .models import Certificate
            from services.certificate_service import get_certificate_service

            if not instance.course.has_certificates:
                return

            if not Certificate.objects.filter(user=instance.user, course=instance.course, is_revoked=False).exists():
                logger.info(f"Generating certificate for user {instance.user_id} completing course {instance.course_id}")
                cert_service = get_certificate_service()
                certificate = cert_service.generate_certificate(
                    user=instance.user,
                    course=instance.course,
                    enrollment=instance
                )
                if certificate:
                    logger.info(f"Certificate generated successfully: {certificate.certificate_id}")
                    _emit_event('certificate.generated', user=instance.user, course=instance.course, certificate=certificate)
                else:
                    logger.error(f"Failed to generate certificate for user {instance.user_id}, course {instance.course_id}")
        except Exception as e:
            logger.error(f"Error generating certificate: {e}", exc_info=True)


@receiver(post_save, sender=CourseRequest)
def on_course_request_created(sender, instance, created, **kwargs):
    """
    Handle automatic course generation when a new CourseRequest is created.
    
    When PlatformSettings.course_generation_mode = 'automatic':
    - Auto-approve requests with priority='critical' OR demand_count >= threshold
    - Queue for generation immediately
    """
    if not created:
        return
    
    from api.core.models import PlatformSettings
    from tasks.course_generation_tasks import generate_course_from_request
    
    settings = PlatformSettings.load()
    
    # Only process in automatic mode
    if settings.course_generation_mode != 'automatic':
        logger.debug(f"Course generation mode is '{settings.course_generation_mode}', skipping auto-generation")
        return
    
    # Check if request qualifies for auto-approval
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
    
    # Auto-approve the request
    logger.info(
        f"Auto-approving CourseRequest #{instance.id}: '{instance.title}' "
        f"(priority={instance.priority}, demand_count={instance.demand_count})"
    )
    
    instance.approve(auto=True)
    
    # Queue for generation
    queue = django_rq.get_queue("default")
    queue.enqueue(
        generate_course_from_request,
        instance.id,
        None,  # No admin user for auto-generated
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
