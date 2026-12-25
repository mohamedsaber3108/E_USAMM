"""
Gamification Signals — Auto-progress tracking for Global Challenges.

Listens to XPTransaction creation and updates active challenge participants
based on their action_type. Also creates notifications when challenges
are activated.
"""

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone

from .models import XPTransaction, GlobalChallenge, ChallengeParticipant


@receiver(post_save, sender="users.UserProfile")
def bump_leaderboard_cache_version(sender, instance, **kwargs):
    """A profile save (opt-out or name change) invalidates every cached board."""
    from django.core.cache import cache
    from .leaderboard_view import LEADERBOARD_VERSION_KEY

    try:
        cache.incr(LEADERBOARD_VERSION_KEY)
    except ValueError:
        cache.set(LEADERBOARD_VERSION_KEY, 1, None)


@receiver(post_save, sender=XPTransaction)
def update_challenge_progress(sender, instance, created, **kwargs):
    """
    When XP is earned, check if the user has active global challenges
    that match the XP source and increment their progress.
    """
    if not created:
        return

    user = instance.user
    source = instance.source  # e.g. 'course_complete', 'simulation_complete', 'card_complete'

    # Map XP sources to challenge action types
    SOURCE_TO_ACTION = {
        'course_complete': 'complete_courses',
        'course_completed': 'complete_courses',
        'bundle_complete': 'complete_bundles',
        'bundle_completed': 'complete_bundles',
        'simulation_complete': 'complete_simulations',
        'simulation_completed': 'complete_simulations',
        'certificate_earned': 'earn_certificates',
        'badge_earned': 'earn_badges',
        'card_complete': 'complete_cards',
        'card_completed': 'complete_cards',
        'streak_bonus': 'maintain_streak',
    }

    action_type = SOURCE_TO_ACTION.get(source)
    if not action_type:
        return

    _advance_user_challenges(user, action_type)

    # Find active participations matching this action type
    participations = ChallengeParticipant.objects.filter(
        user=user,
        status='active',
        challenge__status='active',
        challenge__action_type=action_type,
        challenge__ends_at__gte=timezone.now(),
    ).select_related('challenge')

    for participation in participations:
        participation.progress += 1
        if participation.progress >= participation.challenge.target_count:
            participation.status = 'completed'
            participation.completed_at = timezone.now()
            participation.save(update_fields=['progress', 'status', 'completed_at'])
            _award_challenge_rewards(participation)
        else:
            participation.save(update_fields=['progress'])

    # Also check 'reach_xp' challenges
    xp_participations = ChallengeParticipant.objects.filter(
        user=user,
        status='active',
        challenge__status='active',
        challenge__action_type='reach_xp',
        challenge__ends_at__gte=timezone.now(),
    ).select_related('challenge')

    if xp_participations.exists():
        from django.db.models import Sum
        total_xp = XPTransaction.objects.filter(user=user).aggregate(
            total=Sum('amount')
        )['total'] or 0

        for p in xp_participations:
            p.progress = min(total_xp, p.challenge.target_count)
            if p.progress >= p.challenge.target_count:
                p.status = 'completed'
                p.completed_at = timezone.now()
                p.save(update_fields=['progress', 'status', 'completed_at'])
                _award_challenge_rewards(p)
            else:
                p.save(update_fields=['progress'])


@receiver(pre_save, sender=GlobalChallenge)
def notify_on_challenge_activation(sender, instance, **kwargs):
    """
    When a challenge status changes to 'active', notify all eligible users.
    """
    if not instance.pk:
        return

    try:
        old = GlobalChallenge.objects.get(pk=instance.pk)
    except GlobalChallenge.DoesNotExist:
        return

    if old.status != 'active' and instance.status == 'active':
        _notify_eligible_users(instance)


def _award_challenge_rewards(participation):
    """Award XP and badge when a user completes a challenge."""
    challenge = participation.challenge
    user = participation.user

    # Award XP
    if challenge.xp_reward > 0:
        XPTransaction.objects.create(
            user=user,
            amount=challenge.xp_reward,
            source='challenge_complete',
            description=f'Completed challenge: {challenge.title}',
            source_type='global_challenge',
            source_id=challenge.id,
        )

    # Award badge
    if challenge.badge_reward:
        from .models import UserBadge
        UserBadge.objects.get_or_create(
            user=user,
            badge=challenge.badge_reward,
        )

    # Create completion notification
    from api.notifications.models import Notification
    Notification.objects.create(
        user=user,
        notif_type='achievement',
        title=f'🎉 Challenge Completed: {challenge.title}',
        body=f'Congratulations! You earned {challenge.xp_reward} XP'
             + (f' and the "{challenge.badge_reward.title}" badge!' if challenge.badge_reward else '!'),
        action_url='/leaderboard',
        action_text='View',
        related_type='global_challenge',
        related_id=challenge.id,
    )


def _notify_eligible_users(challenge):
    """Notify all eligible users about a new active challenge."""
    from api.users.models import User
    from api.notifications.models import Notification

    users = User.objects.filter(is_active=True)

    # Filter by min_level if set
    if challenge.min_level > 0:
        from django.db.models import Sum
        users_with_xp = XPTransaction.objects.values('user').annotate(
            total=Sum('amount')
        ).filter(total__gte=challenge.min_level * 100)
        eligible_ids = [u['user'] for u in users_with_xp]
        users = users.filter(id__in=eligible_ids)

    notifications = [
        Notification(
            user=user,
            notif_type='system',
            title=f'{challenge.icon} New Challenge: {challenge.title}',
            body=f'{challenge.description[:150]}... Join now and earn {challenge.xp_reward} XP!',
            action_url='/leaderboard',
            action_text='Join',
            related_type='global_challenge',
            related_id=challenge.id,
        )
        for user in users[:500]  # Cap at 500 to prevent timeout
    ]

    Notification.objects.bulk_create(notifications)


def _advance_user_challenges(user, action_type):
    """Advance the learner's joined (classic) challenges for this action.

    This is the only place UserChallenge progress moves; the API no longer
    accepts a client increment.
    """
    from django.db import transaction
    from .models import UserChallenge

    now = timezone.now()
    with transaction.atomic():
        rows = (
            UserChallenge.objects.select_for_update()
            .filter(
                user=user,
                status="active",
                challenge__active=True,
                challenge__action_type=action_type,
                challenge__starts_at__lte=now,
                challenge__ends_at__gte=now,
            )
            .select_related("challenge")
        )
        finished = []
        for uc in rows:
            uc.progress += 1
            if uc.progress >= uc.challenge.target_count:
                uc.status = "completed"
                uc.completed_at = now
                uc.save(update_fields=["progress", "status", "completed_at"])
                finished.append(uc)
            else:
                uc.save(update_fields=["progress"])

    if finished:
        from services.gamification_service import get_gamification_service

        gamif = get_gamification_service()
        for uc in finished:
            gamif.award_xp(
                user=user,
                amount=uc.challenge.xp_reward,
                source="challenge_complete",
                source_type="challenge",
                source_id=uc.challenge_id,
                description=f"Completed challenge: {uc.challenge.title}",
            )
