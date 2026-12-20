"""Throttles for the live classroom (RQ-065). Own file, own scopes, built-in fallback rates.

Join is limited per user AND per real client address, so a join code cannot be guessed by a script
or by many accounts from one place.
"""
from rest_framework.throttling import SimpleRateThrottle

from api.core.throttles import ClientIPScopedThrottle


class _UserScoped(SimpleRateThrottle):
    fallback_rate = None

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate

    def get_cache_key(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class LiveJoinThrottle(_UserScoped):
    scope = "live_join"
    fallback_rate = "10/min"


class LiveJoinIPThrottle(ClientIPScopedThrottle):
    scope = "live_join_ip"
    fallback_rate = "600/min"  # a full 300-seat room can sit behind one network; the per-user limit stays at 10/min


class LivePollThrottle(_UserScoped):
    scope = "live_poll"
    fallback_rate = "60/min"  # a 2 s poll is 30/min; room for one tab reload


class LiveRespondThrottle(_UserScoped):
    scope = "live_respond"
    fallback_rate = "20/min"


class RoomFeedThrottle(_UserScoped):
    scope = "room_feed"
    fallback_rate = "30/min"


class DeckHandoutThrottle(_UserScoped):
    scope = "deck_handout"
    fallback_rate = "10/min"  # a PDF costs CPU; 10 a minute per user is plenty


class LiveControlThrottle(_UserScoped):
    scope = "live_control"
    fallback_rate = "120/min"
