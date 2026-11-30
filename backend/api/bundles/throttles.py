from rest_framework.throttling import SimpleRateThrottle

from api.core.throttles import ClientIPMixin


class PromotionApplyThrottle(ClientIPMixin, SimpleRateThrottle):
    """Per-client-IP limit for the public promotion `apply` check (own scope)."""

    scope = "promo_apply"

    def get_rate(self):
        # Fallback keeps the throttle on if a settings file has no entry.
        return self.THROTTLE_RATES.get(self.scope) or "20/hour"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }
