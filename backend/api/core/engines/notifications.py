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
        'type': 'course',
        'send_email': False,
    },
    'course.completed': {
        'title': 'Course Completed!',
        'title_ar': 'تم إكمال الدورة!',
        'template': 'Congratulations! You completed {course_title}',
        'template_ar': 'تهانينا! لقد أكملت {course_title}',
        'type': 'course',
        'send_email': True,
        'email_category': 'course_completion',
    },
    'assessment.passed': {
        'title': 'Assessment Passed!',
        'title_ar': 'نجحت في التقييم!',
        'template': 'You passed the assessment for {course_title} with {score}%',
        'template_ar': 'لقد نجحت في تقييم {course_title} بنسبة {score}%',
        'type': 'achievement',
        'send_email': True,
        'email_category': 'achievement',
    },
    'certificate.generated': {
        'title': 'Certificate Ready!',
        'title_ar': 'الشهادة جاهزة!',
        'template': 'Your certificate for {course_title} is ready to download',
        'template_ar': 'شهادتك لدورة {course_title} جاهزة للتحميل',
        'type': 'achievement',
        'send_email': True,
        'email_category': 'certificate',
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
    'bundle.completed': {
        'title': 'Bundle Completed!',
        'title_ar': 'تم إكمال الحزمة!',
        'template': 'Congratulations! You completed the {bundle_title} bundle',
        'template_ar': 'تهانينا! لقد أكملت حزمة {bundle_title}',
        'type': 'achievement',
        'send_email': True,
        'email_category': 'achievement',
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

            body = rule['template'].format(**kwargs)

            Notification.objects.create(
                user=user,
                title=rule['title'],
                body=body,
                notif_type=rule.get('type', 'system'),
            )

            if rule.get('send_email'):
                self._send_email(user, rule['title'], body, rule.get('email_category', ''))

        except ImportError:
            logger.warning("Notification model not available")
        except Exception as e:
            logger.error(f"Notification creation failed: {e}")

    def _send_email(self, user, subject, message, category=""):
        """Queue email via existing background task."""
        try:
            from api.core.tasks import send_email_in_background
            send_email_in_background.delay(
                subject=subject,
                html_body=message,
                recipient_list=[user.email],
                category=category,
            )
        except Exception as e:
            logger.error(f"Email queue failed: {e}")


notification_engine = NotificationEngine()
