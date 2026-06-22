from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet
from rest_framework.decorators import action
from rest_framework.mixins import CreateModelMixin
from .serializers import ForgetPasswordSerializer, ConfirmPasswordResetSerializer
from .throttles import CustomForgetPasswordSustained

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

    @ratelimit_view(key="ip", rate="5/m", method="POST")
    def post(self, request):
        from dj_rest_auth.views import LoginView

        view = LoginView()
        view.request = request
        view.format_kwarg = None
        return view.post(request)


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
