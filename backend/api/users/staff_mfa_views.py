from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import staff_mfa


class _StaffMFAView(APIView):
    permission_classes = [IsAdminUser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not staff_mfa.otp_available():
            from rest_framework.exceptions import APIException
            exc = APIException("MFA backend not installed.")
            exc.status_code = 503
            raise exc


class StaffMFAEnrolView(_StaffMFAView):
    def post(self, request):
        try:
            uri = staff_mfa.start_enrolment(request.user)
        except ValueError:
            return Response({"detail": "already_enrolled"}, status=status.HTTP_409_CONFLICT)
        return Response({"otpauth_uri": uri})


class StaffMFAConfirmView(_StaffMFAView):
    def post(self, request):
        codes = staff_mfa.confirm_enrolment(request.user, str(request.data.get("code", "")))
        if codes is None:
            return Response({"detail": "invalid_code"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"recovery_codes": codes})


class StaffMFAVerifyView(_StaffMFAView):
    def post(self, request):
        code = str(request.data.get("code", ""))
        recovery = str(request.data.get("recovery_code", ""))
        ok = False
        if code:
            ok = staff_mfa.verify_totp(request.user, code)
        elif recovery:
            ok = staff_mfa.verify_recovery_code(request.user, recovery)
        if not ok:
            return Response({"detail": "invalid_code"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"verified": True})
