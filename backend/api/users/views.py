from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet
from rest_framework.decorators import action
from rest_framework.mixins import CreateModelMixin
from .serializers import ForgetPasswordSerializer, ConfirmPasswordResetSerializer
from .throttles import CustomForgetPasswordSustained
from django.core.cache import cache
from django.db.models import Count, Q

# Import rate limiting decorator
from api.core.decorators import ratelimit_view


class UserView(APIView):
    """
    User endpoints
    """

    def delete(self, request):
        user = request.user
        user.delete()
        response = Response(status=status.HTTP_204_NO_CONTENT)

        # Clear auth/session cookies
        response.delete_cookie("ecomm-auth")
        response.delete_cookie("ecomm-refresh")
        response.delete_cookie("sessionid")
        response.delete_cookie("csrftoken")

        return response


class RateLimitedLoginView(APIView):
    """
    Login view with rate limiting to prevent brute force attacks.
    Limited to 5 attempts per minute per IP.
    """

    permission_classes = [AllowAny]

    @ratelimit_view(key="ip", rate="5/m", method="POST", account_rate="10/15m", on_cache_down="local")
    def post(self, request):
        from dj_rest_auth.views import LoginView

        view = LoginView()
        view.request = request
        view.format_kwarg = None
        response = view.post(request)

        if response.status_code == 200:
            try:
                from api.core.engines.event_bus import EventBus
                EventBus.emit('user.login', event_type='user.login', user=request.user)
            except Exception:
                pass

        return response


class RateLimitedLogoutView(APIView):
    """
    Logout view that blacklists the refresh token.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        from rest_framework_simplejwt.tokens import RefreshToken

        try:
            # Try to get refresh token from cookie
            refresh = request.COOKIES.get("ecomm-refresh")
            if refresh:
                token = RefreshToken(refresh)
                token.blacklist()
        except Exception:
            pass  # Token may already be invalid or not exist

        response = Response({"detail": "Successfully logged out."})
        response.delete_cookie("ecomm-auth")
        response.delete_cookie("ecomm-refresh")
        return response


class ResetPasswordView(GenericViewSet, CreateModelMixin):
    permission_classes = [AllowAny]
    serializer_class = ForgetPasswordSerializer
    throttle_classes = [CustomForgetPasswordSustained]

    @action(
        detail=False,
        methods=["post"],
        serializer_class=ConfirmPasswordResetSerializer,
        throttle_classes=[],
    )
    def confirm(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Password reset successfully."})


class DashboardStatsView(APIView):
    """
    Unified dashboard statistics endpoint.
    Returns all user learning data in a single optimized query.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        cache_key = f"dashboard_stats_{user.id}"

        # Try cache first (30 second TTL)
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)

        # Import models here to avoid circular imports
        from api.courses.models import CourseEnrollment, Certificate
        from api.gamification.models import UserBadge

        # Get enrollments data
        enrollments = CourseEnrollment.objects.filter(user=user)
        total_enrollments = enrollments.count()
        active_courses = enrollments.filter(
            Q(status='active') | Q(status='in_progress')
        ).count()
        completed_courses = enrollments.filter(status='completed').count()

        # Get certificates
        certificates = Certificate.objects.filter(user=user, is_revoked=False)
        total_certificates = certificates.count()
        recent_certificates = certificates.order_by('-issued_date')[:3].values(
            'id', 'certificate_id', 'course__title', 'course__title_ar',
            'issued_date', 'pdf_file'
        )

        # Get badges
        user_badges = UserBadge.objects.filter(user=user).select_related('badge')
        total_badges = user_badges.count()
        recent_badges = user_badges.order_by('-earned_at')[:3].values(
            'id', 'badge__title', 'badge__title_ar', 'badge__icon',
            'badge__color_hex', 'badge__rarity', 'earned_at'
        )

        # Get user profile data
        profile = user.profile
        streak_data = {
            'current': profile.current_streak,
            'longest': profile.longest_streak,
            'last_activity': profile.last_activity_date.isoformat() if profile.last_activity_date else None,
        }

        xp_data = {
            'total': profile.total_xp,
            'current_level': profile.current_level,
            'level_name': profile.level_name,
        }

        # Build response
        data = {
            'enrollments': {
                'total': total_enrollments,
                'active': active_courses,
                'completed': completed_courses,
            },
            'certificates': {
                'count': total_certificates,
                'recent': list(recent_certificates),
            },
            'badges': {
                'count': total_badges,
                'recent': list(recent_badges),
            },
            'streak': streak_data,
            'xp': xp_data,
            'profile': {
                'learning_pace': profile.learning_pace,
                'skill_level': profile.skill_level,
                'language': profile.language,
            },
        }

        # Cache for 30 seconds
        cache.set(cache_key, data, 30)

        return Response(data)



def revoke_sessions(user):
    """End every session of `user` now: refuse older tokens and blacklist refresh tokens."""
    from django.utils import timezone
    from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

    from django.contrib.sessions.models import Session
    from django.db import transaction

    with transaction.atomic():
        user.sessions_valid_after = timezone.now()
        user.save(update_fields=["sessions_valid_after"])
        count = 0
        for token in OutstandingToken.objects.filter(user=user):
            _, created = BlacklistedToken.objects.get_or_create(token=token)
            count += int(created)
        # Django /admin/ sessions: drop every live session that belongs to this user.
        for session in Session.objects.filter(expire_date__gt=timezone.now()).iterator():
            if str(session.get_decoded().get("_auth_user_id")) == str(user.pk):
                session.delete()
                count += 1
    return count


class RevokeMySessionsView(APIView):
    """POST /api/v1/auth/sessions/revoke/ : sign out everywhere (EDU-SEC-10)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.conf import settings

        revoked = revoke_sessions(request.user)
        response = Response({"detail": "Signed out on every device.", "revoked": revoked})
        for name in (settings.REST_AUTH.get("JWT_AUTH_COOKIE", "ecomm-auth"),
                     settings.REST_AUTH.get("JWT_AUTH_REFRESH_COOKIE", "ecomm-refresh")):
            response.delete_cookie(name, path="/")
        return response


class AdminRevokeUserSessionsView(APIView):
    """POST /api/v1/auth/admin/users/<id>/revoke-sessions/ : superuser ends a user's sessions; audited."""

    permission_classes = [IsAuthenticated]

    def post(self, request, user_id):
        from django.contrib.auth import get_user_model
        from django.db import transaction

        from api.core.audit import record

        if not request.user.is_superuser:
            return Response({"detail": "Only a superuser can end another person's sessions."}, status=status.HTTP_403_FORBIDDEN)
        target = get_user_model().objects.filter(pk=user_id).first()
        if target is None:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        with transaction.atomic():
            revoked = revoke_sessions(target)
            record(request.user, "update", "User", object_id=target.pk, object_repr=target.email,
                   changes={"sessions_revoked": True, "sessions_ended": revoked}, request=request)
        return Response({"detail": "Sessions ended.", "revoked": revoked})



def _session_refresh_view():
    """Cookie-aware refresh (dj-rest-auth) that also applies the EDU-SEC-10 session rules.

    The frontend posts {} with cookies; plain simplejwt TokenRefreshView reads only the
    body, so every refresh failed (400) and learners had to sign in again each hour.
    """
    from dj_rest_auth.jwt_auth import CookieTokenRefreshSerializer, get_refresh_view
    from django.contrib.auth import get_user_model
    from django.db import transaction
    from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
    from rest_framework_simplejwt.settings import api_settings as jwt_settings
    from rest_framework_simplejwt.tokens import RefreshToken

    from api.core.authentication import session_is_allowed

    class SessionRefreshSerializer(CookieTokenRefreshSerializer):
        def validate(self, attrs):
            raw = self.extract_refresh_token()
            try:
                token = RefreshToken(raw)
            except (TokenError, TypeError, ValueError) as exc:
                raise InvalidToken("Token is invalid or expired.") from exc
            user = get_user_model().objects.filter(pk=token.get(jwt_settings.USER_ID_CLAIM)).first()
            if user is None or not user.is_active or not session_is_allowed(user, token):
                raise InvalidToken("Session ended. Please sign in again.")
            # Rotation must be atomic: simplejwt checks the blacklist and then writes the row,
            # so two parallel refreshes with one token could both pass. Lock the token's row
            # until the blacklist write commits; the second request then sees it and fails.
            with transaction.atomic():
                OutstandingToken.objects.select_for_update().filter(jti=token["jti"]).first()
                return super().validate(attrs)

    class SessionCookieTokenRefreshView(get_refresh_view()):
        serializer_class = SessionRefreshSerializer

        @ratelimit_view(key="ip", rate="30/m", method="POST", on_cache_down="local")
        def post(self, request, *args, **kwargs):
            return super().post(request, *args, **kwargs)

    return SessionCookieTokenRefreshView


SessionCookieTokenRefreshView = _session_refresh_view()
