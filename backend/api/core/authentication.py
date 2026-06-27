from rest_framework.exceptions import AuthenticationFailed
from dj_rest_auth.jwt_auth import JWTCookieAuthentication


class SafeJWTCookieAuthentication(JWTCookieAuthentication):
    """Returns None on invalid tokens instead of raising 401."""
    def authenticate(self, request):
        try:
            return super().authenticate(request)
        except AuthenticationFailed:
            return None
