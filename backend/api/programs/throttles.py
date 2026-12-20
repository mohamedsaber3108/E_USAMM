"""Throttles owned by the programs app (kept out of core/throttles.py to avoid shared edits)."""
from rest_framework.throttling import SimpleRateThrottle


class BuilderOutlineThrottle(SimpleRateThrottle):
    """Per-user limit on outline requests (each one spends AI credits)."""

    scope = "program_builder_outline"
    fallback_rate = "10/hour"

    def get_cache_key(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate


class BuilderSessionsThrottle(BuilderOutlineThrottle):
    """Per-user limit on starting session decks (each start can queue many AI calls)."""

    scope = "program_builder_sessions"
    fallback_rate = "6/hour"


class BuilderPricingThrottle(BuilderOutlineThrottle):
    """Per-user limit on price band requests (each one spends AI credits)."""

    scope = "program_builder_pricing"
    fallback_rate = "6/hour"


class BuilderPriceDecideThrottle(BuilderOutlineThrottle):
    """Per-user limit on price decisions (no AI spend, but each one writes a row and an audit entry)."""

    scope = "program_builder_price_decide"
    fallback_rate = "60/hour"


class CheckinThrottle(SimpleRateThrottle):
    """Per-user limit on QR check-in and survey submits, so a code cannot be guessed by a script."""

    scope = "program_checkin"
    fallback_rate = "10/min"

    def get_cache_key(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate
