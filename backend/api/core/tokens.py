"""Session rules for JWTs (EDU-SEC-10 part 1).

Every token minted at sign-in carries `auth_time` (when the person signed in).
Refresh rotation keeps the claim, and access tokens copy it from their refresh token,
so the original sign-in time follows the whole session.
"""

import secrets

from django.utils import timezone
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

AUTH_TIME_CLAIM = "auth_time"
# Random id of one sign-in. Copied by refresh rotation and into access tokens, so it
# names the session. Staff step-up (api.users.staff_mfa) is bound to it.
SID_CLAIM = "sid"


def new_session_id():
    return secrets.token_hex(16)


def issue_refresh_token(user):
    """Use this instead of RefreshToken.for_user so the sign-in time is recorded."""
    token = RefreshToken.for_user(user)
    token[AUTH_TIME_CLAIM] = int(timezone.now().timestamp())
    token[SID_CLAIM] = new_session_id()
    return token


class SessionTokenObtainPairSerializer(TokenObtainPairSerializer):
    """dj-rest-auth's JWT_TOKEN_CLAIMS_SERIALIZER: adds auth_time at password sign-in."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token[AUTH_TIME_CLAIM] = int(timezone.now().timestamp())
        token[SID_CLAIM] = new_session_id()
        return token


def session_key(request):
    """Stable id of the caller's sign-in session, "" when the request has no token.

    Tokens minted before the sid claim existed fall back to their auth_time/iat.
    """
    auth = getattr(request, "auth", None)
    if not hasattr(auth, "get"):
        return ""
    sid = auth.get(SID_CLAIM)
    if isinstance(sid, str) and sid:
        return sid[:64]
    started = auth.get(AUTH_TIME_CLAIM) or auth.get("iat")
    return f"t{int(started)}" if isinstance(started, (int, float)) else ""


def session_start(validated_token):
    """Sign-in time of a token: auth_time, else iat (tokens minted before this change)."""
    value = validated_token.get(AUTH_TIME_CLAIM) or validated_token.get("iat")
    return int(value) if value is not None else None
