"""
Event Bus - Decoupled communication between platform features.

Instead of signals scattered across apps, the EventBus provides a centralized,
typed event system that engines subscribe to. This allows any new feature to
automatically inherit behaviors (XP, notifications, analytics) by emitting
standard events.

Usage:
    # Emit an event (from anywhere)
    EventBus.emit('course.completed', user=user, course=course)

    # Handle an event (in engine setup)
    @event_handler('course.completed')
    def award_completion_xp(user, course, **kwargs):
        GamificationEngine.award_xp(user, 'course_complete', ref=course)
"""

import logging
from collections import defaultdict
from functools import wraps
from typing import Callable

logger = logging.getLogger('engines.events')

_handlers: dict[str, list[Callable]] = defaultdict(list)


class EventBus:
    """
    Platform-wide event system. Synchronous by default, with optional
    async dispatch via django-rq for heavy handlers.
    """

    # Standard platform events - any feature can emit these
    EVENTS = {
        # Content lifecycle
        'content.created',
        'content.updated',
        'content.published',
        'content.translated',

        # User progress
        'card.completed',
        'lesson.completed',
        'course.enrolled',
        'course.completed',
        'assessment.passed',
        'assessment.failed',
        'simulation.completed',
        'bundle.completed',
        'path.milestone_reached',

        # Gamification triggers
        'xp.awarded',
        'badge.earned',
        'streak.updated',
        'challenge.completed',
        'level.up',

        # User actions
        'user.registered',
        'user.onboarded',
        'user.login',
        'user.profile_updated',

        # System
        'certificate.generated',
        'notification.sent',
        'email.sent',
    }

    @classmethod
    def emit(cls, event: str, **kwargs):
        """
        Emit an event to all registered handlers.
        Handlers execute synchronously in registration order.
        Failures in one handler don't block others.
        """
        handlers = _handlers.get(event, [])
        if not handlers:
            return

        for handler in handlers:
            try:
                handler(**kwargs)
            except Exception as e:
                logger.error(
                    f"Event handler error: {event} -> {handler.__name__}: {e}",
                    exc_info=True
                )

    @classmethod
    def subscribe(cls, event: str, handler: Callable):
        """Register a handler for an event."""
        _handlers[event].append(handler)

    @classmethod
    def get_handlers(cls, event: str) -> list[Callable]:
        """Get all handlers for an event (for testing/debugging)."""
        return _handlers.get(event, [])

    @classmethod
    def clear(cls, event: str = None):
        """Clear handlers (for testing). If no event, clears all."""
        if event:
            _handlers.pop(event, None)
        else:
            _handlers.clear()


def event_handler(*events: str):
    """
    Decorator to register a function as handler for one or more events.

    Usage:
        @event_handler('course.completed', 'simulation.completed')
        def notify_completion(user, **kwargs):
            ...
    """
    def decorator(func: Callable):
        for event in events:
            EventBus.subscribe(event, func)

        @wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        return wrapper
    return decorator
