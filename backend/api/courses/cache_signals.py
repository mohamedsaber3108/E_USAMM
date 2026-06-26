"""
Cache invalidation signals for courses app.

This module contains Django signals that automatically invalidate
cache when related models are created, updated, or deleted.
"""

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
import logging

from .models import Course, CourseCategory, Card, CourseReview

logger = logging.getLogger(__name__)


# Cache key patterns
COURSE_LIST_PATTERN = "course_list:*"
COURSE_DETAIL_PATTERN = "course_detail:{}"
CATEGORY_LIST_KEY = "category_list"


def invalidate_course_list_cache():
    """Invalidate all course list cache keys."""
    # In production with Redis, we would use SCAN to find matching keys
    # For now, we'll use a version-based approach
    try:
        current_version = cache.get("course_list_version", 0)
        cache.set("course_list_version", current_version + 1, None)
        logger.debug("Invalidated course list cache")
    except Exception as e:
        logger.error(f"Failed to invalidate course list cache: {e}")


def invalidate_course_detail_cache(slug):
    """Invalidate cache for a specific course."""
    cache_key = COURSE_DETAIL_PATTERN.format(slug)
    try:
        cache.delete(cache_key)
        logger.debug(f"Invalidated course detail cache: {cache_key}")
    except Exception as e:
        logger.error(f"Failed to invalidate course detail cache: {e}")


def invalidate_category_list_cache():
    """Invalidate category list cache."""
    try:
        cache.delete(CATEGORY_LIST_KEY)
        logger.debug("Invalidated category list cache")
    except Exception as e:
        logger.error(f"Failed to invalidate category list cache: {e}")


@receiver(post_save, sender=Course)
@receiver(post_delete, sender=Course)
def on_course_change(sender, instance, **kwargs):
    """Invalidate cache when a course is created, updated, or deleted."""
    invalidate_course_list_cache()
    if instance.slug:
        invalidate_course_detail_cache(instance.slug)
    # Also invalidate category cache if course category changed
    if hasattr(instance, "category") and instance.category:
        invalidate_category_list_cache()


@receiver(post_save, sender=CourseCategory)
@receiver(post_delete, sender=CourseCategory)
def on_category_change(sender, instance, **kwargs):
    """Invalidate cache when a category is created, updated, or deleted."""
    invalidate_category_list_cache()
    # Also invalidate course list as categories affect filtering
    invalidate_course_list_cache()


@receiver(post_save, sender=Card)
@receiver(post_delete, sender=Card)
def on_card_change(sender, instance, **kwargs):
    """Invalidate cache when a card is created, updated, or deleted."""
    if instance.course:
        invalidate_course_detail_cache(instance.course.slug)
        invalidate_course_list_cache()


@receiver(post_save, sender=CourseReview)
@receiver(post_delete, sender=CourseReview)
def on_review_change(sender, instance, **kwargs):
    """Invalidate cache when a review is created, updated, or deleted."""
    if instance.course:
        invalidate_course_detail_cache(instance.course.slug)


def connect_signals():
    """Connect all cache invalidation signals."""
    # Signals are automatically connected via Django's signal mechanism
    # when this module is imported
    logger.info("Cache invalidation signals connected")


# Connect signals when module is imported
connect_signals()
