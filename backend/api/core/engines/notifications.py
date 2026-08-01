"""
Notification Engine - Event-driven notification dispatch.

Subscribes to platform events and automatically creates notifications
and sends emails based on configurable rules. No per-feature notification
code needed - just emit the event.

Extends the existing notification_service.py without modifying it.
"""

import logging
from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus

logger = logging.getLogger('engines.notifications')

# Notification rules: event -> notification config
DEFAULT_NOTIFICATION_RULES = {
    'course.enrolled': {
        'title': 'Course Enrolled',
        'title_ar': 'تم التسجيل في الدورة',
        'template': 'You enrolled in {course_title}',
        'template_ar': 'لقد سجلت في {course_title}',
        'type': 'enrollment',
        'send_email': False,
    },
    'course.completed': {
        'title': 'Course Completed!',
        'title_ar': 'تم إكمال الدورة!',
        'template': 'Congratulations! You completed {course_title}',
        'template_ar': 'تهانينا! لقد أكملت {course_title}',
        'type': 'completion',
        'send_email': True,
    },
    'assessment.passed': {
        'title': 'Assessment Passed!',
        'title_ar': 'نجحت في التقييم!',
        'template': 'You passed the assessment for {course_title} with {score}%',
        'template_ar': 'لقد نجحت في تقييم {course_title} بنسبة {score}%',
        'type': 'achievement',
        'send_email': True,
    },
    'certificate.generated': {
        'title': 'Certificate Ready!',
        'title_ar': 'الشهادة جاهزة!',
        'template': 'Your certificate for {course_title} is ready to download',
        'template_ar': 'شهادتك لدورة {course_title} جاهزة للتحميل',
        'type': 'certificate',
        'send_email': True,
    },
    'badge.earned': {
        'title': 'New Badge Earned!',
        'title_ar': 'حصلت على شارة جديدة!',
        'template': 'You earned the {badge_name} badge',
        'template_ar': 'لقد حصلت على شارة {badge_name}',
        'type': 'achievement',
        'send_email': False,
    },
    'level.up': {
        'title': 'Level Up!',
        'title_ar': 'ارتقيت مستوى!',
        'template': 'You reached level {level}!',
        'template_ar': 'لقد وصلت إلى المستوى {level}!',
        'type': 'achievement',
        'send_email': False,
    },
    'streak.updated': {
        'title': 'Streak Extended!',
        'title_ar': 'تم تمديد السلسلة!',
        'template': '{streak_days} day streak! Keep going!',
        'template_ar': 'سلسلة {streak_days} يوم! استمر!',
        'type': 'streak',
        'send_email': False,
    },
}


class NotificationEngine(BaseEngine):
    """
    Creates notifications and sends emails automatically when events occur.
    """

    name = 'notifications'
    description = 'Automatic notifications and emails on platform events'
    version = '1.0.0'

    def __init__(self):
        self.rules = DEFAULT_NOTIFICATION_RULES.copy()

    def setup(self):
        EngineRegistry.register(self)
        for event in self.rules:
            EventBus.subscribe(event, self._handle_event)

    def _handle_event(self, user=None, event_type=None, **kwargs):
        """Create notification based on event rules."""
        if not user or not event_type:
            return

        rule = self.rules.get(event_type)
        if not rule:
            return

        try:
            from api.notifications.models import Notification

            message = rule['template'].format(**kwargs)
            message_ar = rule['template_ar'].format(**kwargs)

            Notification.objects.create(
                user=user,
                title=rule['title'],
                title_ar=rule.get('title_ar', ''),
                message=message,
                message_ar=message_ar,
                notification_type=rule.get('type', 'info'),
            )

            if rule.get('send_email'):
                self._send_email(user, rule['title'], message)

        except ImportError:
            logger.warning("Notification model not available")
        except Exception as e:
            logger.error(f"Notification creation failed: {e}")

    def _send_email(self, user, subject, message):
        """Queue email via existing background task."""
        try:
            from api.core.tasks import send_email_in_background
            send_email_in_background.delay(
                to_email=user.email,
                subject=subject,
                body=message,
            )
        except Exception as e:
            logger.error(f"Email queue failed: {e}")


notification_engine = NotificationEngine()
