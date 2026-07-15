from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse, HttpResponse
from drf_spectacular.views import SpectacularSwaggerView, SpectacularAPIView
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.cache import cache_page
import os

# Import the comprehensive health check view
from api.core.views import health_check


@cache_page(3600)
def sitemap_xml(request):
    """Dynamic XML sitemap for SEO"""
    from api.courses.models import Course
    domain = os.getenv("FRONTEND_URL", "https://edu.usamif.com").rstrip("/")

    urls = [
        {"loc": f"{domain}/", "priority": "1.0", "changefreq": "daily"},
        {"loc": f"{domain}/courses", "priority": "0.9", "changefreq": "daily"},
        {"loc": f"{domain}/leaderboard", "priority": "0.6", "changefreq": "daily"},
        {"loc": f"{domain}/login", "priority": "0.5", "changefreq": "monthly"},
        {"loc": f"{domain}/register", "priority": "0.5", "changefreq": "monthly"},
    ]

    for course in Course.objects.filter(status="published").only("slug", "updated_at")[:500]:
        urls.append({
            "loc": f"{domain}/courses/{course.slug}",
            "priority": "0.8",
            "changefreq": "weekly",
            "lastmod": course.updated_at.strftime("%Y-%m-%d") if course.updated_at else "",
        })

    xml_items = []
    for u in urls:
        item = f"  <url>\n    <loc>{u['loc']}</loc>\n    <priority>{u['priority']}</priority>\n    <changefreq>{u['changefreq']}</changefreq>"
        if u.get("lastmod"):
            item += f"\n    <lastmod>{u['lastmod']}</lastmod>"
        item += "\n  </url>"
        xml_items.append(item)

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{chr(10).join(xml_items)}
</urlset>"""
    return HttpResponse(xml, content_type="application/xml")


urlpatterns = [
    path("api/v1/health/", health_check, name="health-check"),
    path("api/sitemap.xml", sitemap_xml, name="sitemap"),
    path("i18n/", include("django.conf.urls.i18n")),
    path("admin/", admin.site.urls),
    # auth and user endpoints
    path("api/v1/auth/", include("api.users.urls")),
    path("api/v1/auth/register/", include("dj_rest_auth.registration.urls")),
    # course endpoints
    path("api/v1/", include("api.courses.urls")),
    # new app endpoints - Phase 1
    path("api/v1/careers/", include("api.careers.urls")),
    path("api/v1/gamification/", include("api.gamification.urls")),
    path("api/v1/ai-coach/", include("api.ai_coach.urls")),
    path("api/v1/notifications/", include("api.notifications.urls")),
    path("api/v1/analytics/", include("api.analytics.urls")),
    path("api/v1/sandbox/", include("api.sandbox.urls")),
    path("api/v1/workspace/", include("api.ai_workspace.urls")),
    path("api/v1/onboarding/", include("api.onboarding.urls")),
    path("api/v1/translation/", include("api.translation.urls")),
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
