from django.urls import path

from .views import (
    SessionCookieTokenRefreshView,
    AdminRevokeUserSessionsView,
    RevokeMySessionsView,
    UserView,
    ResetPasswordView,
    RateLimitedLoginView,
    RateLimitedLogoutView,
    DashboardStatsView,
)
from .cognito_views import (
    CognitoRegisterView,
    CognitoVerifyEmailView,
    CognitoResendCodeView,
    CognitoLoginView,
    CognitoMFAVerifyView,
    CognitoForgotPasswordView,
    CognitoResetPasswordView,
)
from .social_views import GoogleSocialLoginView, GitHubSocialLoginView
from .staff_mfa_views import StaffMFAEnrolView, StaffMFAConfirmView, StaffMFAVerifyView, StaffMFARegenerateView, StaffMFAStatusView
from dj_rest_auth.views import UserDetailsView
from rest_framework.routers import DefaultRouter

urlpatterns = [
    path("users/me/", UserView.as_view(), name="delete-users"),
    path("users/me/dashboard-stats/", DashboardStatsView.as_view(), name="dashboard-stats"),
    # Legacy auth (preserved)
    path("login/", RateLimitedLoginView.as_view(), name="login"),
    path("logout/", RateLimitedLogoutView.as_view(), name="logout"),
    path("sessions/revoke/", RevokeMySessionsView.as_view(), name="sessions-revoke"),
    path("admin/users/<int:user_id>/revoke-sessions/", AdminRevokeUserSessionsView.as_view(), name="admin-user-sessions-revoke"),
    path("user/", UserDetailsView.as_view(), name="user-details"),
    path("token/refresh/", SessionCookieTokenRefreshView.as_view(), name="token_refresh"),
    # Cognito auth
    path("cognito/register/", CognitoRegisterView.as_view(), name="cognito-register"),
    path("cognito/verify-email/", CognitoVerifyEmailView.as_view(), name="cognito-verify-email"),
    path("cognito/resend-code/", CognitoResendCodeView.as_view(), name="cognito-resend-code"),
    path("cognito/login/", CognitoLoginView.as_view(), name="cognito-login"),
    path("cognito/mfa/verify/", CognitoMFAVerifyView.as_view(), name="cognito-mfa-verify"),
    path("cognito/forgot-password/", CognitoForgotPasswordView.as_view(), name="cognito-forgot-password"),
    path("cognito/reset-password/", CognitoResetPasswordView.as_view(), name="cognito-reset-password"),
    # Staff TOTP (P06 task 10)
    path("staff-mfa/status/", StaffMFAStatusView.as_view(), name="staff-mfa-status"),
    path("staff-mfa/enrol/", StaffMFAEnrolView.as_view(), name="staff-mfa-enrol"),
    path("staff-mfa/confirm/", StaffMFAConfirmView.as_view(), name="staff-mfa-confirm"),
    path("staff-mfa/verify/", StaffMFAVerifyView.as_view(), name="staff-mfa-verify"),
    path("staff-mfa/recovery-codes/regenerate/", StaffMFARegenerateView.as_view(), name="staff-mfa-regenerate"),
    # Social login
    path("social/google/", GoogleSocialLoginView.as_view(), name="social-google"),
    path("social/github/", GitHubSocialLoginView.as_view(), name="social-github"),
]

router = DefaultRouter()
router.register(r"user/reset-password", ResetPasswordView, basename="ResetPassword")


urlpatterns += router.urls
