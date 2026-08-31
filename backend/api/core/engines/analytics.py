"""
Analytics Engine - Automatic activity tracking on platform events.

Subscribes to events and logs user activities without any per-feature code.
Extends the existing analytics app models.
"""

import logging
from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus

logger = logging.getLogger('engines.analytics')

# Events to track automatically
TRACKABLE_EVENTS = [
    'course.enrolled',
    'course.completed',
    'card.completed',
    'assessment.passed',
    'assessment.failed',
    'simulation.completed',
    'bundle.completed',
    'certificate.generated',
    'badge.earned',
    'level.up',
    'user.login',
]


class AnalyticsEngine(BaseEngine):
    """
    Automatically tracks user activities when platform events occur.
    """

    name = 'analytics'
    description = 'Automatic activity logging and metrics collection'
    version = '1.0.0'

    def setup(self):
        EngineRegistry.register(self)
        for event in TRACKABLE_EVENTS:
            EventBus.subscribe(event, self._track_activity)

    def _track_activity(self, user=None, event_type=None, **kwargs):
        """Log activity to the analytics model."""
        if not user or not event_type:
            return

        try:
            from api.analytics.models import UserActivity

            metadata = {
                k: str(v) for k, v in kwargs.items()
                if k not in ('user', 'event_type') and not callable(v)
            }

            UserActivity.objects.create(
                user=user,
                activity_type=event_type,
                metadata=metadata,
            )
        except ImportError:
            pass
        except Exception as e:
            logger.error(f"Activity tracking failed: {e}")

    def get_user_stats(self, user) -> dict:
        """Get aggregated stats for a user."""
        try:
            from api.analytics.models import UserActivity
            from django.db.models import Count

            stats = (
                UserActivity.objects.filter(user=user)
                .values('activity_type')
                .annotate(count=Count('id'))
            )
            return {s['activity_type']: s['count'] for s in stats}
        except Exception:
            return {}


analytics_engine = AnalyticsEngine()
