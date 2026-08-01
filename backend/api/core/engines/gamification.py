"""
Gamification Engine - Event-driven XP, badges, streaks, and challenges.

Extends the existing gamification_service.py by subscribing to platform events.
Any new feature that emits standard events (course.completed, simulation.completed)
automatically triggers XP awards, badge checks, and streak updates without
custom integration code.

The existing gamification_service remains untouched - this engine calls it.
"""

import logging
from .registry import BaseEngine, EngineRegistry
from .event_bus import event_handler, EventBus

logger = logging.getLogger('engines.gamification')

# XP rules - configurable per event type
DEFAULT_XP_RULES = {
    'card.completed': 10,
    'lesson.completed': 25,
    'course.completed': 100,
    'assessment.passed': 50,
    'simulation.completed': 75,
    'challenge.completed': 50,
    'streak.updated': 5,
    'bundle.completed': 200,
    'path.milestone_reached': 150,
}


class GamificationEngine(BaseEngine):
    """
    Event-driven gamification that automatically awards XP and checks badges
    when platform events occur. No manual integration needed per feature.
    """

    name = 'gamification'
    description = 'Automatic XP, badges, streaks, and level progression'
    version = '1.0.0'

    def __init__(self):
        self.xp_rules = DEFAULT_XP_RULES.copy()

    def setup(self):
        """Register event handlers on startup."""
        EngineRegistry.register(self)
        self._register_handlers()

    def _register_handlers(self):
        """Subscribe to all XP-triggering events."""
        for event in self.xp_rules:
            EventBus.subscribe(event, self._handle_xp_event)

        EventBus.subscribe('xp.awarded', self._check_level_up)
        EventBus.subscribe('xp.awarded', self._check_badges)

    def _handle_xp_event(self, user=None, event_type=None, **kwargs):
        """Award XP based on event type."""
        if not user or not event_type:
            return

        xp_amount = self.xp_rules.get(event_type, 0)
        if xp_amount <= 0:
            return

        try:
            from services.gamification_service import GamificationService
            GamificationService.award_xp(
                user=user,
                amount=xp_amount,
                source=event_type,
                description=kwargs.get('description', f'XP for {event_type}'),
                reference_id=kwargs.get('reference_id'),
                reference_type=kwargs.get('reference_type'),
            )
            EventBus.emit('xp.awarded', user=user, amount=xp_amount, source=event_type)
        except ImportError:
            logger.warning("GamificationService not available")
        except Exception as e:
            logger.error(f"XP award failed: {e}")

    def _check_level_up(self, user=None, **kwargs):
        """Check if user leveled up after XP award."""
        if not user:
            return
        try:
            from services.gamification_service import GamificationService
            leveled_up = GamificationService.check_level_up(user)
            if leveled_up:
                EventBus.emit('level.up', user=user)
        except (ImportError, AttributeError):
            pass

    def _check_badges(self, user=None, **kwargs):
        """Check if user earned any badges after XP award."""
        if not user:
            return
        try:
            from services.gamification_service import GamificationService
            GamificationService.check_and_award_badges(user)
        except (ImportError, AttributeError):
            pass

    def award_xp(self, user, event_type: str, **kwargs):
        """Public method to manually award XP via the engine."""
        kwargs['event_type'] = event_type
        self._handle_xp_event(user=user, **kwargs)


gamification_engine = GamificationEngine()
