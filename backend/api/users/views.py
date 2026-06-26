from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet
from rest_framework.decorators import action
from rest_framework.mixins import CreateModelMixin
from .serializers import ForgetPasswordSerializer, ConfirmPasswordResetSerializer
from .throttles import CustomForgetPasswordSustained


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
