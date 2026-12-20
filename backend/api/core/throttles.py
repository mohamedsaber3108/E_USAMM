"""Throttles keyed on the real client address (EDU-SEC-11).

DRF's default get_ident() trusts the whole X-Forwarded-For header when NUM_PROXIES
is unset, so a client could send a new value on every request and get a fresh
counter. These classes use api.core.decorators.client_ip instead (nginx overwrites
X-Real-IP with $remote_addr; X-Forwarded-For is never read).
"""

from rest_framework.throttling import (
    AnonRateThrottle,
    SimpleRateThrottle,
    UserRateThrottle,
)

from .decorators import client_ip


class ClientIPMixin:
    def get_ident(self, request):
        return client_ip(request)


class ClientIPAnonRateThrottle(ClientIPMixin, AnonRateThrottle):
    """Global anonymous limit, per real client IP."""


class ClientIPUserRateThrottle(ClientIPMixin, UserRateThrottle):
    """Global user limit: per user when signed in, per real client IP otherwise."""


class ClientIPScopedThrottle(ClientIPMixin, SimpleRateThrottle):
    """Per-IP limit with its own scope and a built-in fallback rate."""

    fallback_rate = None

    def get_rate(self):
        # Fallback keeps the throttle on if a settings file has no entry.
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class JourneyAttemptThrottle(SimpleRateThrottle):
    """Per-user limit on journey card attempts (stops quiz brute force)."""

    scope = "journey_attempt"
    fallback_rate = "30/min"

    def get_rate(self):
        # Fallback keeps the throttle on if a settings file has no entry.
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate

    def get_cache_key(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class JourneyHintThrottle(JourneyAttemptThrottle):
    """Per-user limit on journey hint calls (each call writes one HintUse row)."""

    scope = "journey_hint"
    fallback_rate = "30/min"


class ProgramEnrollThrottle(SimpleRateThrottle):
    """Per-user limit on program enrolment."""

    scope = "program_enroll"
    fallback_rate = "20/min"

    def get_rate(self):
        # Fallback keeps the throttle on if a settings file has no entry.
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate

    def get_cache_key(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class DiscussionWriteThrottle(SimpleRateThrottle):
    """Per-user limit on discussion writes (threads, posts, reports, reactions)."""

    scope = "discussion_write"
    fallback_rate = "20/min"

    def get_rate(self):
        # Fallback keeps the throttle on if a settings file has no entry.
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate

    def get_cache_key(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class LiaImportUploadThrottle(SimpleRateThrottle):
    """Per-user limit on LiaScript uploads (P27-13a; each upload can start paid AI calls)."""

    scope = "lia_import_upload"
    fallback_rate = "10/hour"

    def get_rate(self):
        # Fallback keeps the throttle on if a settings file has no entry.
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate

    def get_cache_key(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class WorkspaceHintThrottle(UserRateThrottle):
    """Per-user limit on AI workspace hints (each hint is a paid AI call)."""

    scope = "workspace_hint"
    fallback_rate = "20/hour"

    def get_rate(self):
        # Fallback keeps the throttle on if a settings file has no entry.
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate


class LeaderboardNearbyThrottle(UserRateThrottle):
    """Per-user limit on the nearby leaderboard (each call scans all XP totals)."""

    scope = "leaderboard_nearby"
    fallback_rate = "30/min"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate


class CspReportThrottle(ClientIPScopedThrottle):
    """Per-client-IP limit for the public CSP report endpoint."""

    scope = "csp_report"
    fallback_rate = "30/min"


class LandingSectionsThrottle(ClientIPScopedThrottle):
    """Per-client-IP limit for the public landing sections read (P07-S2-T07)."""

    scope = "landing_sections"
    fallback_rate = "60/min"


class ContactFormThrottle(ClientIPScopedThrottle):
    """Per-client-IP limit for the public contact form."""

    scope = "contact_form"
    fallback_rate = "5/hour"
