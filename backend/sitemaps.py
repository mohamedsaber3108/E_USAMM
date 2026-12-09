"""
SEO Sitemaps for E-USAM Platform
Generates XML sitemaps for courses, categories, and static pages
"""

from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from api.courses.models import Course, CourseCategory, Domain


class CourseSitemap(Sitemap):
    """Sitemap for published courses"""
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Course.objects.filter(status="published", is_internal=False).select_related("category")

    def location(self, obj):
        return f"/courses/{obj.slug}"

    def lastmod(self, obj):
        return obj.updated_at

    def _urls(self, page, site, protocol):
        urls = super()._urls(page, site, protocol)
        for url in urls:
            url["image"] = {
                "loc": url["item"].thumbnail.url if url["item"].thumbnail else None,
                "title": url["item"].title,
            } if hasattr(url.get("item"), "thumbnail") and url["item"].thumbnail else None
        return urls


class CategorySitemap(Sitemap):
    """Sitemap for course categories"""
    changefreq = "monthly"
    priority = 0.6

    def items(self):
        return CourseCategory.objects.filter(is_active=True)

    def location(self, obj):
        return f"/courses?category={obj.slug}"


class DomainSitemap(Sitemap):
    """Sitemap for domains"""
    changefreq = "monthly"
    priority = 0.7

    def items(self):
        return Domain.objects.filter(active=True)

    def location(self, obj):
        return f"/courses?domain={obj.slug}"


class StaticSitemap(Sitemap):
    """Sitemap for static pages"""
    changefreq = "daily"
    priority = 1.0

    def items(self):
        return [
            ("home", "/"),
            ("courses", "/courses"),
            ("login", "/login"),
            ("register", "/register"),
            ("career-paths", "/career-paths"),
            ("leaderboard", "/leaderboard"),
            ("certificates", "/certificates"),
            ("ai-coach", "/ai-coach"),
        ]

    def location(self, obj):
        return obj[1]

    def priority(self, obj):
        priorities = {
            "home": 1.0,
            "courses": 0.9,
            "login": 0.5,
            "register": 0.5,
            "career-paths": 0.7,
            "leaderboard": 0.6,
            "certificates": 0.6,
            "ai-coach": 0.7,
        }
        return priorities.get(obj[0], 0.5)


# Combined sitemap dictionary for Django's sitemap framework
sitemaps = {
    "courses": CourseSitemap,
    "categories": CategorySitemap,
    "domains": DomainSitemap,
    "static": StaticSitemap,
}