"""Throttles for the payments API."""

from django.conf import settings
from rest_framework.throttling import SimpleRateThrottle

from api.core.throttles import ClientIPMixin


class PromoPreviewThrottle(ClientIPMixin, SimpleRateThrottle):
    """
    Cap on the promo preview route (stops code guessing). Own cache scope, per
    signed-in user (per client IP if somehow anonymous). Rate comes from
    settings.PROMO_PREVIEW_THROTTLE_RATE (default 20/min).
    """

    scope = "promo_preview"

    def get_rate(self):
        return getattr(settings, "PROMO_PREVIEW_THROTTLE_RATE", "20/min")

    def get_cache_key(self, request, view):
        user = getattr(request, "user", None)
        ident = f"u{user.pk}" if user is not None and user.is_authenticated else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class PromoCheckoutThrottle(SimpleRateThrottle):
    """
    Per-user cap on checkout requests that carry a promo_code (stops code
    guessing). Own scope `promo_checkout`, separate from `promo_preview`. Rate: settings.PROMO_CHECKOUT_THROTTLE_RATE (default 20/hour).
    Requests without a promo_code are not counted.
    """

    scope = "promo_checkout"

    def get_rate(self):
        return getattr(settings, "PROMO_CHECKOUT_THROTTLE_RATE", "20/hour")

    def get_cache_key(self, request, view):
        data = getattr(request, "data", None)
        code = data.get("promo_code") if hasattr(data, "get") else None
        if not (code and str(code).strip()):
            return None
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            ident = f"u{user.pk}"
        else:
            ident = self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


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
