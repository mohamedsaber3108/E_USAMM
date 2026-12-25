from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse, HttpResponse
from drf_spectacular.views import SpectacularSwaggerView, SpectacularAPIView
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.sitemaps.views import sitemap
import os

# Import the comprehensive health check view
from api.core.views import health_check, contact_form, global_search
from api.core.views_public_counters import public_counters
from api.admin_ai.views_flags import MyFlagsView
from api.core.views_csp import csp_report
from api.core.views_landing import landing_sections

# Import sitemaps
from sitemaps import sitemaps
from api.courses.views_seo import course_seo_page
from api.courses.views_h5p import h5p_content


# Django admin is superuser-only. The middleware hides it with a 404 unless the request is direct from localhost.
admin.site.has_permission = lambda request: bool(
    request.user.is_active and request.user.is_superuser
)

urlpatterns = [
    path("api/v1/health/", health_check, name="health-check"),
    path("api/v1/public/counters/", public_counters, name="public-counters"),
    path("api/v1/contact/", contact_form, name="contact-form"),
    path("api/v1/search/", global_search, name="global-search"),
    path("api/v1/flags/", MyFlagsView.as_view(), name="my-flags"),
    path("api/v1/ops/csp-report/", csp_report, name="csp-report"),
    path("api/v1/ops/landing-sections/", landing_sections, name="landing-sections"),
    path("h5p-content/<str:sha256>/<str:token>/<path:rel_path>", h5p_content, name="h5p-content"),  # P27-08a
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="django.contrib.sitemaps.views.sitemap"),
    path("seo/courses/<slug:slug>/", course_seo_page, name="seo-course"),
    path("seo/shell/", include("api.core.urls_seo")),  # WT-02a, 404 while WT_SEO_SHELL_ENABLED is off
    path("i18n/", include("django.conf.urls.i18n")),
    # Legacy Django admin lives here so /admin/ belongs to the React admin SPA.
    path("django-admin/", admin.site.urls),
    # auth and user endpoints
    path("api/v1/auth/", include("api.users.urls")),
    path("api/v1/auth/register/", include("dj_rest_auth.registration.urls")),
    # course endpoints
    path("api/v1/", include("api.courses.urls")),
    # P13C T8: packages and features admin read API (no overlap with the course pricing paths above)
    path("api/v1/pricing/admin/", include("api.billing.urls")),
    # P13C T3: public packages list (switch pricing.packages_public, default off)
    path("api/v1/pricing/packages/", include("api.billing.urls_public")),
    # new app endpoints - Phase 1
    path("api/v1/programs/", include("api.programs.urls")),
    path("api/v1/decks/", include("api.decks.urls")),
    path("api/v1/discussions/", include("api.discussions.urls")),
    path("api/v1/careers/", include("api.careers.urls")),
    path("api/v1/gamification/", include("api.gamification.urls")),
    path("api/v1/ai-coach/", include("api.ai_coach.urls")),
    path("api/v1/notifications/", include("api.notifications.urls")),
    path("api/v1/analytics/", include("api.analytics.urls")),
    path("api/v1/sandbox/", include("api.sandbox.urls")),
    path("api/v1/workspace/", include("api.ai_workspace.urls")),
    path("api/v1/onboarding/", include("api.onboarding.urls")),
    path("api/v1/translation/", include("api.translation.urls")),
    path("api/v1/marketing/", include("api.marketing.urls")),
     path("api/v1/simulations/", include("api.simulations.urls")),
     path("api/v1/bundles/", include("api.bundles.urls")),
     path("api/v1/payments/", include("api.payments.urls")),
     path("api/v1/practice/", include("api.practice.urls")),
     path("api/v1/legal/", include("api.legal.urls")),
     # Knowledge & Sources
    path("api/v1/learning/", include("api.learning.urls")),
    path("api/v1/strategy-studio/", include("api.strategy_studio.urls")),
    path("api/v1/knowledge/", include("api.knowledge.urls")),
    path("api/v1/admin/approvals/", include("api.ops.urls")),
    path("api/v1/admin/import/", include("api.people.urls")),
    path("api/v1/admin/access/", include("api.access.urls")),
    path("api/v1/admin/users/", include("api.users.urls_bulk")),
    path("api/v1/admin/security/", include("api.users.urls_security")),
    path("api/v1/admin/xp-rules/", include("api.gamification.urls_admin")),
    path("api/v1/admin/learner-risk/", include("api.analytics.urls_risk")),
     # Admin AI Chat
    path("api/v1/admin/", include("api.admin_ai.urls")),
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

from django.conf import settings as _settings
if getattr(_settings, "DEBUG", False) and "silk" in _settings.INSTALLED_APPS:
    urlpatterns += [
        path("silk/", include("silk.urls", namespace="silk")),
    ]
