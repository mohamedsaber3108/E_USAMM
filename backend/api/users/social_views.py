import requests as http_requests
from django.conf import settings
from django.contrib.auth import get_user_model
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from api.core.tokens import issue_refresh_token
from django.utils import timezone
from api.users.serializers import AGE_CONFIRM_MESSAGE, is_age_confirmed

User = get_user_model()


def _set_jwt_cookies(response, user):
    refresh = issue_refresh_token(user)
    access = str(refresh.access_token)
    refresh_str = str(refresh)

    cookie_settings = {
        "httponly": True,
        "secure": getattr(settings, "SESSION_COOKIE_SECURE", False),
        "samesite": getattr(settings, "SESSION_COOKIE_SAMESITE", "Lax"),
        "domain": getattr(settings, "SESSION_COOKIE_DOMAIN", None),
    }
    response.set_cookie(
        "ecomm-auth", access,
        max_age=getattr(settings, "SIMPLE_JWT", {}).get("ACCESS_TOKEN_LIFETIME", 300),
        **cookie_settings,
    )
    response.set_cookie(
        "ecomm-refresh", refresh_str,
        max_age=getattr(settings, "SIMPLE_JWT", {}).get("REFRESH_TOKEN_LIFETIME", 86400),
        **cookie_settings,
    )
    return response


def _get_or_create_social_user(email, first_name="", last_name="", provider="", age_confirmed=False):
    """Return (user, None) or (None, error Response).

    18+ only (owner ruling 2026-12-06): an existing account logs in as before.
    A NEW account is created only when the client sent age_confirmed=true.
    """
    try:
        return User.objects.get(email=email), None
    except User.DoesNotExist:
        pass
    if not age_confirmed:
        return None, Response(
            {
                "detail": AGE_CONFIRM_MESSAGE,
                "code": "age_confirmation_required",
                "age_confirmed": [AGE_CONFIRM_MESSAGE],
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    user = User.objects.create_user(
        email=email,
        first_name=first_name or email.split("@")[0],
        last_name=last_name or "",
        password=None,
    )
    user.profile.age_confirmed_at = timezone.now()
    user.profile.save(update_fields=["age_confirmed_at"])
    return user, None


class GoogleSocialLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        credential = request.data.get("credential") or request.data.get("access_token")
        if not credential:
            return Response(
                {"detail": "Google credential is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        client_id = getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "")
        if not client_id:
            return Response(
                {"detail": "Google OAuth is not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            idinfo = id_token.verify_oauth2_token(
                credential, google_requests.Request(), client_id
            )
        except ValueError:
            return Response(
                {"detail": "Invalid Google token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        email = idinfo.get("email")
        if not email:
            return Response(
                {"detail": "Email not provided by Google."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user, blocked = _get_or_create_social_user(
            email=email,
            first_name=idinfo.get("given_name", ""),
            last_name=idinfo.get("family_name", ""),
            provider="google",
            age_confirmed=is_age_confirmed(request.data.get("age_confirmed")),
        )
        if blocked:
            return blocked

        response = Response({
            "detail": "Login successful.",
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
            },
        })
        return _set_jwt_cookies(response, user)


class GitHubSocialLoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        code = request.data.get("code")
        if not code:
            return Response(
                {"detail": "GitHub authorization code is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        client_id = getattr(settings, "GITHUB_OAUTH_CLIENT_ID", "")
        client_secret = getattr(settings, "GITHUB_OAUTH_CLIENT_SECRET", "")
        if not client_id or not client_secret:
            return Response(
                {"detail": "GitHub OAuth is not configured."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        token_resp = http_requests.post(
            "https://github.com/login/oauth/access_token",
            json={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
            },
            headers={"Accept": "application/json"},
            timeout=10,
        )
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            return Response(
                {"detail": token_data.get("error_description", "Failed to exchange GitHub code.")},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user_resp = http_requests.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
            },
            timeout=10,
        )
        gh_user = user_resp.json()

        email = gh_user.get("email")
        if not email:
            emails_resp = http_requests.get(
                "https://api.github.com/user/emails",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/json",
                },
                timeout=10,
            )
            for e in emails_resp.json():
                if e.get("primary") and e.get("verified"):
                    email = e["email"]
                    break

        if not email:
            return Response(
                {"detail": "Could not retrieve a verified email from GitHub."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        name = gh_user.get("name", "") or ""
        parts = name.split(" ", 1)
        first_name = parts[0] if parts else ""
        last_name = parts[1] if len(parts) > 1 else ""

        user, blocked = _get_or_create_social_user(
            email=email,
            first_name=first_name,
            last_name=last_name,
            provider="github",
            age_confirmed=is_age_confirmed(request.data.get("age_confirmed")),
        )
        if blocked:
            return blocked

        response = Response({
            "detail": "Login successful.",
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
            },
        })
        return _set_jwt_cookies(response, user)
