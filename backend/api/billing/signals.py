"""P13B-S2-T06: when a learner gets an entitlement, issue the certificates they were owed."""

from django.db.models.signals import post_save
from django.dispatch import receiver

from api.billing.models import EntitlementOverride, UserPackage
from api.billing.pending_certificates import resolve_after_commit


@receiver(post_save, sender=UserPackage)
@receiver(post_save, sender=EntitlementOverride)
def _grant_saved(sender, instance, **kwargs):
    if instance.user_id:
        resolve_after_commit(instance.user_id)


def connect_subscription():
    from api.payments.models import Subscription

    def _sub_saved(sender, instance, **kwargs):
        if instance.user_id:
            resolve_after_commit(instance.user_id)

    post_save.connect(_sub_saved, sender=Subscription, dispatch_uid="billing_pendingcert_subscription")
