from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.utils import timezone
from .models import Card, CardProgress

# ============================================================================
# SIGNALS (for auto-updating calculated fields)
# ============================================================================

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.utils import timezone


@receiver([post_save, post_delete], sender=Card)
def update_course_totals(sender, instance, **kwargs):
    """Auto-update course total_cards and total_points when cards change"""
    instance.course.calculate_totals()


@receiver(post_save, sender=CardProgress)
def update_enrollment_progress(sender, instance, created, **kwargs):
    """Auto-update enrollment progress when cards are revealed"""
    if instance.is_revealed:
        instance.enrollment.update_progress()
