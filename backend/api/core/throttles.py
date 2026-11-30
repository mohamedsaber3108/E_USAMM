from rest_framework.throttling import SimpleRateThrottle


class ContactFormThrottle(SimpleRateThrottle):
    """Per-client-IP limit for the public contact form (own scope, EDU-SEC-11)."""

    scope = "contact_form"

    def get_rate(self):
        # Fallback keeps the throttle on if a settings file has no entry.
        return self.THROTTLE_RATES.get(self.scope) or "5/hour"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }
