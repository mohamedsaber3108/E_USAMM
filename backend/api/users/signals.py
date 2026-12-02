import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, UserProfile


def _emit_event(event_type, **kwargs):
    """Safely emit an engine event (no-op if engines not loaded)."""
    try:
        from api.core.engines.event_bus import EventBus
        EventBus.emit(event_type, event_type=event_type, **kwargs)
    except Exception:
        logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Create UserProfile when User is created"""
    if created:
        UserProfile.objects.create(user=instance)
        _emit_event('user.registered', user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Save UserProfile when User is saved"""
    if hasattr(instance, "profile"):
        instance.profile.save()


@receiver(post_save, sender=UserProfile)
def on_profile_updated(sender, instance, created, **kwargs):
    """Emit event when user profile is updated"""
    if not created:
        _emit_event('user.profile_updated', user=instance.user, profile=instance)
