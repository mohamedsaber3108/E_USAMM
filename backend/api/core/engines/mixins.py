"""
Reusable model mixins that any feature can inherit to gain standardized behavior.

These extend Django models without modifying existing ones. Existing models
can adopt these mixins gradually via migrations.
"""

from django.db import models
from django.conf import settings


class ProgressTrackableMixin(models.Model):
    """
    Mixin for any entity that tracks user progress (0-100%).
    Used by: CourseEnrollment, UserBundle, UserCareerJourney, LearningPath

    Any new trackable feature inherits this to get consistent progress behavior.
    """

    progress_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="Completion percentage (0.00 - 100.00)"
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)

    class Meta:
        abstract = True

    def mark_completed(self):
        """Mark as completed. Subclass to add custom completion logic."""
        from django.utils import timezone
        if not self.is_completed:
            self.is_completed = True
            self.completed_at = timezone.now()
            self.progress_percent = 100
            self.save(update_fields=['is_completed', 'completed_at', 'progress_percent'])
            return True
        return False

    def update_progress(self, completed_count: int, total_count: int):
        """Recalculate progress percentage."""
        if total_count <= 0:
            return
        new_progress = round((completed_count / total_count) * 100, 2)
        if new_progress != float(self.progress_percent):
            self.progress_percent = min(new_progress, 100)
            if new_progress >= 100 and not self.is_completed:
                self.mark_completed()
            else:
                self.save(update_fields=['progress_percent'])


class LocalizedMixin(models.Model):
    """
    Marker mixin for models that have _ar fields.
    Provides helper method to get localized field value.
    """

    class Meta:
        abstract = True

    def get_localized(self, field_name: str, lang: str = 'en') -> str:
        """Get field value in requested language, fallback to English."""
        if lang == 'ar':
            ar_value = getattr(self, f'{field_name}_ar', None)
            if ar_value:
                return ar_value
        return getattr(self, field_name, '')


class AuditableMixin(models.Model):
    """
    Mixin for models that track who created/modified them.
    """

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='%(class)s_created',
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='%(class)s_updated',
    )

    class Meta:
        abstract = True


class SortableMixin(models.Model):
    """
    Mixin for models that have a display order.
    """

    display_order = models.PositiveIntegerField(default=0, db_index=True)

    class Meta:
        abstract = True
        ordering = ['display_order']


class PublishableMixin(models.Model):
    """
    Mixin for content that goes through draft -> published lifecycle.
    """

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('review', 'In Review'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def publish(self):
        """Publish this content."""
        from django.utils import timezone
        self.status = 'published'
        self.published_at = timezone.now()
        self.save(update_fields=['status', 'published_at'])

    @property
    def is_published(self):
        return self.status == 'published'
