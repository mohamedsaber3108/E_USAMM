"""
Admin Audit Middleware - Automatically logs all admin create/update/delete actions.
"""

from django.contrib.admin.models import LogEntry, ADDITION, CHANGE, DELETION
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=LogEntry)
def capture_admin_action(sender, instance, created, **kwargs):
    """Mirror Django's built-in LogEntry to our AdminAuditLog for better UI."""
    if not created:
        return

    from api.core.models import AdminAuditLog

    action_map = {ADDITION: "create", CHANGE: "update", DELETION: "delete"}

    try:
        AdminAuditLog.objects.create(
            user=instance.user,
            action=action_map.get(instance.action_flag, "unknown"),
            model_name=instance.content_type.model if instance.content_type else "",
            object_id=instance.object_id or "",
            object_repr=instance.object_repr[:200],
            changes={"message": instance.get_change_message()},
        )
    except Exception:
        pass  # Never break admin for audit logging
