from django.apps import AppConfig


class BillingConfig(AppConfig):
    """Entitlement catalogue (P13B). Not api.payments.billing, which is a module there."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "api.billing"
    label = "billing"
    verbose_name = "Entitlements (features and packages)"

    def ready(self):
        from api.billing import signals

        signals.connect_subscription()
