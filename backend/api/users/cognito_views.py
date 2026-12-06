"""
Cognito authentication views.

All Cognito interaction happens server-side via boto3 — the frontend
sends credentials/codes to these endpoints, and the backend talks to
Cognito, validates tokens, syncs the Django user, and issues JWT cookies.
"""

import logging
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from api.core.tokens import issue_refresh_token
from django.conf import settings

from api.core.decorators import ratelimit_view
from api.users.serializers import AGE_CONFIRM_MESSAGE, is_age_confirmed
from services.cognito_service import (
    cognito_sign_up,
    cognito_confirm_sign_up,
    cognito_resend_confirmation_code,
    cognito_initiate_auth,
    cognito_respond_to_mfa_challenge,
    cognito_forgot_password,
    cognito_confirm_forgot_password,
    validate_cognito_token,
    get_or_create_user_from_cognito,
    AgeConfirmationRequired,
    EmailNotVerified,
)

logger = logging.getLogger(__name__)


def _age_required_response():
    return Response(
        {
            "detail": AGE_CONFIRM_MESSAGE,
            "code": "age_confirmation_required",
            "age_confirmed": [AGE_CONFIRM_MESSAGE],
        },
        status=status.HTTP_400_BAD_REQUEST,
    )


def _set_jwt_cookies(response, user):
    """Issue local JWT cookies for a Django user (same as dj-rest-auth does)."""
    refresh = issue_refresh_token(user)
    access_token = str(refresh.access_token)
    refresh_token = str(refresh)

    cookie_settings = {
        "httponly": True,
        "samesite": settings.REST_AUTH.get("JWT_AUTH_SAMESITE", "Lax"),
        "secure": settings.REST_AUTH.get("JWT_AUTH_SECURE", True),
        "path": "/",
    }

    response.set_cookie(
        settings.REST_AUTH.get("JWT_AUTH_COOKIE", "ecomm-auth"),
        access_token,
        max_age=settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds(),
        **cookie_settings,
    )
    response.set_cookie(
        settings.REST_AUTH.get("JWT_AUTH_REFRESH_COOKIE", "ecomm-refresh"),
        refresh_token,
        max_age=settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds(),
        **cookie_settings,
    )
    return response


class CognitoRegisterView(APIView):
    """
    POST /auth/cognito/register/
    Register user in Cognito. Cognito sends email verification code via SES.
    """
    permission_classes = [AllowAny]

    @ratelimit_view(key="ip", rate="10/h", method="POST", on_cache_down="local")
    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        password = request.data.get("password", "")
        first_name = request.data.get("first_name", "")
        last_name = request.data.get("last_name", "")

        if not all([email, password, first_name, last_name]):
            return Response(
                {"detail": "email, password, first_name, last_name are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 18+ only (owner ruling 2026-12-06).
        if not is_age_confirmed(request.data.get("age_confirmed")):
            return Response(
                {"detail": AGE_CONFIRM_MESSAGE, "age_confirmed": [AGE_CONFIRM_MESSAGE]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = cognito_sign_up(email, password, first_name, last_name)
        except Exception as e:
            return self._sign_up_error(e)

        # Carry the 18+ confirmation: create the local row now (same helper as
        # login; User + Profile in one atomic block) so the first login finds it.
        # An existing row is reused, not duplicated. Runs only after sign_up succeeded.
        try:
            get_or_create_user_from_cognito(
                {"email": email, "given_name": first_name, "family_name": last_name},
                age_confirmed=True,
                create_only=True,
            )
        except Exception as e:
            # No PII in the log line. A retry hits UsernameExistsException (clear 400);
            # the first login with the 18+ flag then creates the row. No 500 loop.
            # Error type only: the message can hold the email. No user id exists yet.
            logger.error("Cognito register: local user create failed after sign_up (%s)", type(e).__name__)
            return Response(
                {"detail": "Your account was created but setup did not finish. "
                           "Please verify your email, then log in and confirm you are 18 or older."},
                status=status.HTTP_202_ACCEPTED,
            )

        delivery = result.get("CodeDeliveryDetails", {})
        return Response({
            "detail": "Registration successful. Please check your email for the verification code.",
            "user_sub": result.get("UserSub"),
            "code_delivery": {
                "destination": delivery.get("Destination", ""),
                "method": delivery.get("DeliveryMedium", "EMAIL"),
                "attribute": delivery.get("AttributeName", "email"),
            },
        }, status=status.HTTP_201_CREATED)

    @staticmethod
    def _sign_up_error(e):
        error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
        msg = str(e)

        if error_code == "UsernameExistsException":
            msg = "A user with this email already exists."
        elif error_code == "InvalidPasswordException":
            msg = "Password does not meet requirements. Must be 8+ characters with uppercase, lowercase, number, and symbol."
        elif error_code == "InvalidParameterException":
            msg = "Invalid parameter. Check email format and password requirements."

        logger.warning(f"Cognito register failed: {error_code} - {e}")
        return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)


class CognitoVerifyEmailView(APIView):
    """
    POST /auth/cognito/verify-email/
    Confirm signup with the 6-digit code from email.
    """
    permission_classes = [AllowAny]

    # Numbers are proposals. Per IP and per hashed email.
    @ratelimit_view(key="ip", rate="10/h", method="POST", account_rate="10/15m", on_cache_down="local")
    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        code = request.data.get("code", "").strip()

        if not email or not code:
            return Response(
                {"detail": "email and code are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            cognito_confirm_sign_up(email, code)
            return Response({"detail": "Email verified successfully. You can now sign in."})
        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            msg = str(e)

            if error_code == "CodeMismatchException":
                msg = "Invalid verification code."
            elif error_code == "ExpiredCodeException":
                msg = "Verification code has expired. Request a new one."
            elif error_code == "NotAuthorizedException":
                msg = "This account is already verified."

            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)


class CognitoResendCodeView(APIView):
    """
    POST /auth/cognito/resend-code/
    Resend the email verification code.
    """
    permission_classes = [AllowAny]

    @ratelimit_view(key="ip", rate="3/h", method="POST", on_cache_down="local")
    def post(self, request):
        email = request.data.get("email", "").strip().lower()

        if not email:
            return Response(
                {"detail": "email is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = cognito_resend_confirmation_code(email)
            delivery = result.get("CodeDeliveryDetails", {})
            return Response({
                "detail": "Verification code resent.",
                "code_delivery": {
                    "destination": delivery.get("Destination", ""),
                    "method": delivery.get("DeliveryMedium", "EMAIL"),
                },
            })
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CognitoLoginView(APIView):
    """
    POST /auth/cognito/login/
    Authenticate with Cognito. On success, syncs Django user and issues JWT cookies.
    If MFA is required, returns the challenge session for the frontend to handle.
    """
    permission_classes = [AllowAny]

    @ratelimit_view(key="ip", rate="5/m", method="POST", account_rate="10/15m", on_cache_down="local")
    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        password = request.data.get("password", "")

        if not email or not password:
            return Response(
                {"detail": "email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = cognito_initiate_auth(email, password)
        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            msg = "Unable to log in with provided credentials."

            if error_code == "NotAuthorizedException":
                msg = "Incorrect email or password."
            elif error_code == "UserNotConfirmedException":
                return Response({
                    "detail": "Email not verified. Please verify your email first.",
                    "requires_verification": True,
                    "email": email,
                }, status=status.HTTP_403_FORBIDDEN)
            elif error_code == "UserNotFoundException":
                msg = "No account found with this email."
            elif error_code == "PasswordResetRequiredException":
                return Response({
                    "detail": "Password reset required. Please reset your password.",
                    "requires_password_reset": True,
                }, status=status.HTTP_403_FORBIDDEN)

            return Response({"detail": msg}, status=status.HTTP_401_UNAUTHORIZED)

        challenge = result.get("ChallengeName")
        if challenge in ("SMS_MFA", "SOFTWARE_TOKEN_MFA"):
            return Response({
                "detail": "MFA code required.",
                "mfa_required": True,
                "challenge_name": challenge,
                "session": result["Session"],
                "email": email,
            }, status=status.HTTP_200_OK)

        auth_result = result.get("AuthenticationResult", {})
        id_token = auth_result.get("IdToken", "")

        if not id_token:
            return Response(
                {"detail": "Authentication failed — no token received."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        try:
            claims = validate_cognito_token(id_token)
            user = get_or_create_user_from_cognito(
                claims, age_confirmed=is_age_confirmed(request.data.get("age_confirmed"))
            )
        except AgeConfirmationRequired:
            return _age_required_response()
        except EmailNotVerified:
            return Response(
                {"detail": "Email not verified. Please verify your email first.", "requires_verification": True},
                status=status.HTTP_403_FORBIDDEN,
            )
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit("user.login", event_type="user.login", user=user)
        except Exception:
            pass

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


class CognitoMFAVerifyView(APIView):
    """
    POST /auth/cognito/mfa/verify/
    Complete MFA challenge after login.
    """
    permission_classes = [AllowAny]

    # Numbers are proposals. Per IP and per hashed email.
    @ratelimit_view(key="ip", rate="10/m", method="POST", account_rate="10/15m", on_cache_down="closed")
    def post(self, request):
        session = request.data.get("session", "")
        mfa_code = request.data.get("code", "").strip()
        email = request.data.get("email", "").strip().lower()
        challenge_name = request.data.get("challenge_name", "SMS_MFA")

        if not all([session, mfa_code, email]):
            return Response(
                {"detail": "session, code, and email are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = cognito_respond_to_mfa_challenge(
                session=session,
                mfa_code=mfa_code,
                email=email,
                challenge_name=challenge_name,
            )
        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            msg = "Invalid MFA code."
            if error_code == "ExpiredCodeException":
                msg = "MFA code has expired. Please log in again."
            elif error_code == "CodeMismatchException":
                msg = "Incorrect MFA code. Please try again."
            return Response({"detail": msg}, status=status.HTTP_401_UNAUTHORIZED)

        auth_result = result.get("AuthenticationResult", {})
        id_token = auth_result.get("IdToken", "")

        if not id_token:
            return Response(
                {"detail": "MFA verification failed."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        try:
            claims = validate_cognito_token(id_token)
            user = get_or_create_user_from_cognito(
                claims, age_confirmed=is_age_confirmed(request.data.get("age_confirmed"))
            )
        except AgeConfirmationRequired:
            return _age_required_response()
        except EmailNotVerified:
            return Response(
                {"detail": "Email not verified. Please verify your email first.", "requires_verification": True},
                status=status.HTTP_403_FORBIDDEN,
            )
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_401_UNAUTHORIZED)

        response = Response({
            "detail": "MFA verified. Login successful.",
            "user": {
                "id": user.id,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
            },
        })
        return _set_jwt_cookies(response, user)


class CognitoForgotPasswordView(APIView):
    """
    POST /auth/cognito/forgot-password/
    Sends a password reset code to user's email via Cognito/SES.
    """
    permission_classes = [AllowAny]

    @ratelimit_view(key="ip", rate="5/h", method="POST", account_rate="10/15m", on_cache_down="local")
    def post(self, request):
        email = request.data.get("email", "").strip().lower()

        if not email:
            return Response(
                {"detail": "email is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = cognito_forgot_password(email)
            delivery = result.get("CodeDeliveryDetails", {})
            return Response({
                "detail": "Password reset code sent. Check your email.",
                "code_delivery": {
                    "destination": delivery.get("Destination", ""),
                    "method": delivery.get("DeliveryMedium", "EMAIL"),
                },
            })
        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            if error_code == "UserNotFoundException":
                return Response(
                    {"detail": "If an account with that email exists, a reset code has been sent."}
                )
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CognitoResetPasswordView(APIView):
    """
    POST /auth/cognito/reset-password/
    Confirm password reset with the code + new password.
    """
    permission_classes = [AllowAny]

    # Numbers are proposals. Per IP and per hashed email.
    @ratelimit_view(key="ip", rate="10/h", method="POST", account_rate="10/15m", on_cache_down="local")
    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        code = request.data.get("code", "").strip()
        new_password = request.data.get("new_password", "")

        if not all([email, code, new_password]):
            return Response(
                {"detail": "email, code, and new_password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            cognito_confirm_forgot_password(email, code, new_password)

            from django.contrib.auth import get_user_model
            User = get_user_model()
            try:
                user = User.objects.get(email=email)
                user.set_password(new_password)
                user.save(update_fields=["password"])
            except User.DoesNotExist:
                pass

            return Response({"detail": "Password reset successfully. You can now sign in."})
        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            msg = str(e)

            if error_code == "CodeMismatchException":
                msg = "Invalid reset code."
            elif error_code == "ExpiredCodeException":
                msg = "Reset code has expired. Request a new one."
            elif error_code == "InvalidPasswordException":
                msg = "Password does not meet requirements."

            return Response({"detail": msg}, status=status.HTTP_400_BAD_REQUEST)
