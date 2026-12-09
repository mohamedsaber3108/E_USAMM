from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import staff_mfa


class StaffMFAStatusView(APIView):
    """What the admin UI needs to pick enrol screen or step-up prompt."""
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response({**staff_mfa.mfa_status(request.user, request), "required": staff_mfa.mfa_required()})


class StaffMFAEnrolView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        uri, error = staff_mfa.start_enrolment(
            request.user, request,
            password=str(request.data.get("password", "")),
            code=str(request.data.get("code", "")))
        if error:
            return Response({"detail": error}, status=status.HTTP_403_FORBIDDEN)
        return Response({"otpauth_uri": uri})


class StaffMFAConfirmView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        codes = staff_mfa.confirm_enrolment(
            request.user, str(request.data.get("code", "")), request)
        if codes is None:
            return Response({"detail": "invalid_code"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"recovery_codes": codes})


class StaffMFAVerifyView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        code = str(request.data.get("code", ""))
        recovery = str(request.data.get("recovery_code", ""))
        ok = False
        if code:
            ok = staff_mfa.verify_totp(request.user, code, request)
        elif recovery:
            ok = staff_mfa.verify_recovery_code(request.user, recovery, request)
        if not ok:
            return Response({"detail": "invalid_code"}, status=status.HTTP_400_BAD_REQUEST)
        body = {"verified": True}
        if recovery:
            left = staff_mfa.recovery_codes_left(request.user)
            body["recovery_codes_left"] = left
            body["low_recovery_codes"] = left <= 2
        return Response(body)


class StaffMFARegenerateView(APIView):
    """New recovery codes. Always needs a fresh second factor (step-up)."""
    permission_classes = [IsAdminUser]

    def post(self, request):
        staff_mfa.require_recent_mfa(request, force=True)
        try:
            codes = staff_mfa.regenerate_recovery_codes(request.user, request)
        except ValueError:
            return Response({"detail": "not_enrolled"}, status=status.HTTP_409_CONFLICT)
        return Response({"recovery_codes": codes})
