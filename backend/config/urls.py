from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularSwaggerView, SpectacularAPIView
from django.contrib.admin.views.decorators import staff_member_required
import os

urlpatterns = [
    path("i18n/", include("django.conf.urls.i18n")),
    path("admin/", admin.site.urls),
    # auth and user endpoints
    path("api/v1/auth/", include("api.users.urls")),
    path("api/v1/auth/register/", include("dj_rest_auth.registration.urls")),
    # course endpoints
    path("api/v1/", include("api.courses.urls")),
]

# Protected endpoints - only accessible by Django admin users
urlpatterns += [
    path(
        "api/schema/",
        staff_member_required(SpectacularAPIView.as_view()),
        name="schema",
    ),
    path(
        "swagger/",
        staff_member_required(SpectacularSwaggerView.as_view(url_name="schema")),
        name="swagger-ui",
    ),
]

if os.getenv("ENVIRONMENT") == "development":
    urlpatterns += [
        path("silk/", include("silk.urls", namespace="silk")),
    ]
