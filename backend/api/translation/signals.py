"""
Auto-translation signals — triggers Arabic translation when content is
created or updated. All dispatch goes through the unified ArabicEngine,
so every model gets the same quality gate, TranslationJob tracking, and
EventBus emission.

Supported triggers:
  - Course: on publish (existing behaviour preserved)
  - SimulationTemplate: on is_active=True
  - CourseBundle: on creation/update when title_ar is missing
  - CareerGoal: on creation/update when title_ar is missing
"""

import logging
from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)


def _needs_translation(instance, *field_pairs) -> bool:
    """
    Return True if any EN field has content and the corresponding AR field is empty.
    field_pairs: [(en_field, ar_field), ...]
    """
    for en_field, ar_field in field_pairs:
        en_val = getattr(instance, en_field, None)
        ar_val = getattr(instance, ar_field, None)
        if en_val and not ar_val:
            return True
    return False


def _queue(instance, triggered_by: str):
    """Queue translation via ArabicEngine (non-blocking)."""
    if getattr(instance, '_skip_translation_signal', False):
        return
    try:
        from api.core.engines.arabic_engine import arabic_engine
        arabic_engine.translate_async(instance, triggered_by=triggered_by)
    except Exception as e:
        logger.warning(
            f"Auto-translation queue failed for {instance.__class__.__name__} "
            f"pk={instance.pk}: {e}"
        )


# ── Course ────────────────────────────────────────────────────────────────

@receiver(post_save, sender='courses.Course')
def auto_translate_course(sender, instance, created, **kwargs):
    """Auto-queue translation when a course is published with missing Arabic."""
    if instance.status != 'published':
        return
    if not _needs_translation(instance,
                               ('title', 'title_ar'),
                               ('description', 'description_ar')):
        return
    _queue(instance, triggered_by='auto')
    logger.info(f"Auto-translation queued for course: {instance.title}")


# ── SimulationTemplate ────────────────────────────────────────────────────

@receiver(post_save, sender='simulations.SimulationTemplate')
def auto_translate_simulation(sender, instance, created, **kwargs):
    """Auto-queue translation when a simulation template is activated."""
    if not instance.is_active:
        return
    if not _needs_translation(instance,
                               ('title', 'title_ar'),
                               ('description', 'description_ar')):
        return
    _queue(instance, triggered_by='auto')
    logger.info(f"Auto-translation queued for simulation: {instance.title}")


# ── CourseBundle (courses app) ────────────────────────────────────────────

@receiver(post_save, sender='courses.CourseBundle')
def auto_translate_bundle(sender, instance, created, **kwargs):
    """Auto-queue translation when a bundle is created/updated missing Arabic."""
    if not _needs_translation(instance,
                               ('title', 'title_ar'),
                               ('description', 'description_ar')):
        return
    _queue(instance, triggered_by='auto')
    logger.info(f"Auto-translation queued for bundle: {instance.title}")


# ── CareerGoal ────────────────────────────────────────────────────────────

@receiver(post_save, sender='careers.CareerGoal')
def auto_translate_career_goal(sender, instance, created, **kwargs):
    """Auto-queue translation when a career goal is created/updated missing Arabic."""
    if not _needs_translation(instance,
                               ('title', 'title_ar'),
                               ('description', 'description_ar')):
        return
    _queue(instance, triggered_by='auto')
    logger.info(f"Auto-translation queued for career goal: {instance.title}")


# ── Badge ────────────────────────────────────────────────────────────────

@receiver(post_save, sender='gamification.Badge')
def auto_translate_badge(sender, instance, created, **kwargs):
    """Auto-queue translation when a badge is created/updated missing Arabic."""
    if not _needs_translation(instance,
                               ('title', 'title_ar'),
                               ('description', 'description_ar')):
        return
    _queue(instance, triggered_by='auto')
    logger.info(f"Auto-translation queued for badge: {instance.title}")
