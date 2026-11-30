"""
Onboarding Engine - Standardized user onboarding flow with progress tracking.

Manages the first-time user experience:
- Profile completion (interests, goals, experience level)
- Sample course enrollment
- First card reveal
- Gamification introduction
- Dashboard tour

Emits events: onboarding.started, onboarding.step_completed, onboarding.completed
"""

import logging
from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus

logger = logging.getLogger('engines.onboarding')


ONBOARDING_STEPS = [
    {'id': 'profile_setup', 'title': 'Complete your profile', 'order': 1},
    {'id': 'interests_selected', 'title': 'Select your interests', 'order': 2},
    {'id': 'first_course_enrolled', 'title': 'Enroll in your first course', 'order': 3},
    {'id': 'first_card_revealed', 'title': 'Reveal your first learning card', 'order': 4},
    {'id': 'dashboard_tour', 'title': 'Take the dashboard tour', 'order': 5},
]


class OnboardingEngine(BaseEngine):
    """
    Unified onboarding flow with automatic progress tracking.
    """

    name = 'onboarding'
    description = 'Standardized user onboarding with progress tracking'
    version = '1.0.0'

    def __init__(self):
        self.steps = ONBOARDING_STEPS

    def setup(self):
        EngineRegistry.register(self)
        # Auto-track onboarding milestones
        EventBus.subscribe('user.registered', self._start_onboarding)
        EventBus.subscribe('course.enrolled', self._check_first_enrollment)
        EventBus.subscribe('card.completed', self._check_first_card)

    def _start_onboarding(self, user=None, **kwargs):
        """Start onboarding flow when user registers."""
        if not user:
            return

        try:
            from api.onboarding.models import OnboardingProgress

            # Initialize onboarding record if not exists
            progress, created = OnboardingProgress.objects.get_or_create(
                user=user,
                defaults={'current_step': 'profile_setup', 'completed_steps': []}
            )

            if created:
                EventBus.emit('onboarding.started', user=user)
                logger.info(f"Onboarding started for user {user.email}")

        except Exception as e:
            logger.error(f"Onboarding start failed: {e}")

    def _check_first_enrollment(self, user=None, **kwargs):
        """Mark first enrollment step as completed."""
        if not user:
            return

        try:
            from api.onboarding.models import OnboardingProgress
            progress = OnboardingProgress.objects.filter(user=user).first()

            if progress and 'first_course_enrolled' not in progress.completed_steps:
                self.complete_step(user, 'first_course_enrolled')

        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

    def _check_first_card(self, user=None, **kwargs):
        """Mark first card reveal step as completed."""
        if not user:
            return

        try:
            from api.onboarding.models import OnboardingProgress
            progress = OnboardingProgress.objects.filter(user=user).first()

            if progress and 'first_card_revealed' not in progress.completed_steps:
                self.complete_step(user, 'first_card_revealed')

        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

    def get_progress(self, user) -> dict:
        """
        Get user's onboarding progress.
        Returns dict with completed steps and next step.
        """
        try:
            from api.onboarding.models import OnboardingProgress
            progress = OnboardingProgress.objects.filter(user=user).first()

            if not progress:
                return {
                    'started': False,
                    'completed': False,
                    'current_step': None,
                    'completed_steps': [],
                    'total_steps': len(self.steps),
                    'progress_percent': 0,
                }

            completed_count = len(progress.completed_steps)
            return {
                'started': True,
                'completed': progress.is_completed,
                'current_step': progress.current_step,
                'completed_steps': progress.completed_steps,
                'total_steps': len(self.steps),
                'progress_percent': int((completed_count / len(self.steps)) * 100),
            }

        except Exception as e:
            logger.error(f"Get onboarding progress failed: {e}")
            return {'started': False, 'completed': False}

    def complete_step(self, user, step_id: str) -> bool:
        """
        Mark an onboarding step as completed.
        Returns True if successful.
        """
        try:
            from api.onboarding.models import OnboardingProgress
            progress = OnboardingProgress.objects.filter(user=user).first()

            if not progress:
                return False

            if step_id not in progress.completed_steps:
                progress.completed_steps.append(step_id)
                progress.save(update_fields=['completed_steps'])

                EventBus.emit('onboarding.step_completed', user=user, step_id=step_id)

                # Check if onboarding is fully complete
                if len(progress.completed_steps) >= len(self.steps):
                    progress.is_completed = True
                    progress.save(update_fields=['is_completed'])
                    EventBus.emit('onboarding.completed', user=user)
                    logger.info(f"Onboarding completed for user {user.email}")

                return True

        except Exception as e:
            logger.error(f"Complete onboarding step failed: {e}")
            return False

    def skip_onboarding(self, user) -> bool:
        """Allow user to skip onboarding."""
        try:
            from api.onboarding.models import OnboardingProgress
            progress, _ = OnboardingProgress.objects.get_or_create(user=user)
            progress.is_completed = True
            progress.skipped = True
            progress.save(update_fields=['is_completed', 'skipped'])

            EventBus.emit('onboarding.skipped', user=user)
            return True

        except Exception as e:
            logger.error(f"Skip onboarding failed: {e}")
            return False


onboarding_engine = OnboardingEngine()
