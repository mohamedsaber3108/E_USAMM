"""Throttles for the payments API."""

from django.conf import settings
from rest_framework.throttling import SimpleRateThrottle

from api.core.throttles import ClientIPMixin


class PaymentWebhookIPThrottle(ClientIPMixin, SimpleRateThrottle):
    """
    Per-IP cap on the provider webhook route, with its own cache scope so it
    never shares a counter with other endpoints. The rate is read from
    settings.PAYMENT_WEBHOOK_THROTTLE_RATE (default 120/min), so no
    REST_FRAMEWORK rate entry is needed in any settings file.
    """

    scope = "payment_webhook"

    def get_rate(self):
        return getattr(settings, "PAYMENT_WEBHOOK_THROTTLE_RATE", "120/min")

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}
