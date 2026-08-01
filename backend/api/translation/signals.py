"""
Auto-translation signals - triggers translation when courses are created/updated.
"""

import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from api.courses.models import Course

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Course)
def auto_translate_course(sender, instance, created, **kwargs):
    """Auto-queue translation when a course is saved with missing translations."""
    # Only trigger for published courses
    if instance.status != "published":
        return

    # Check if translation is needed
    needs_translation = (
        (instance.title and not instance.title_ar) or
        (instance.description and not instance.description_ar)
    )

    if not needs_translation:
        return

    # Avoid infinite loop: don't re-trigger if we're inside a translation save
    if getattr(instance, '_skip_translation_signal', False):
        return

    try:
        from .engine import translate_course_async
        translate_course_async(instance.id, triggered_by="auto")
        logger.info(f"Auto-translation queued for course: {instance.title}")

        # Emit content.translated event
        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit('content.translated', event_type='content.translated', content_type='course', content=instance, lang='ar')
        except Exception:
            pass
    except Exception as e:
        logger.warning(f"Failed to queue auto-translation for course {instance.id}: {e}")
