from django.urls import path

from .views import (
    UserView,
    ResetPasswordView,
    RateLimitedLoginView,
    RateLimitedLogoutView,
    DashboardStatsView,
)
from dj_rest_auth.views import UserDetailsView
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework.routers import DefaultRouter

urlpatterns = [
    path("users/me/", UserView.as_view(), name="delete-users"),
    path("users/me/dashboard-stats/", DashboardStatsView.as_view(), name="dashboard-stats"),
    path("login/", RateLimitedLoginView.as_view(), name="login"),
    path("logout/", RateLimitedLogoutView.as_view(), name="logout"),
    path("user/", UserDetailsView.as_view(), name="user-details"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]

router = DefaultRouter()
router.register(r"user/reset-password", ResetPasswordView, basename="ResetPassword")


urlpatterns += router.urls
