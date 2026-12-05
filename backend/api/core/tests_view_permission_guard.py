"""
P00 F-02 guard: every DRF view must set permission_classes (or get_permissions)
itself, or be named in REVIEWED_DEFAULT_PERMISSION_VIEWS below.

A view that sets nothing silently gets DEFAULT_PERMISSION_CLASSES
(IsAuthenticatedOrReadOnly: anyone may read). The allowlist starts from the
state when this test was written. Do not add to it without a review: set
permission_classes on the new view instead.
"""
from django.test import SimpleTestCase
from django.urls import get_resolver
from rest_framework.views import APIView

# "module.ClassName" of views that rely on the project default on purpose or are
# third-party. Reviewed 2026-12-05.
REVIEWED_DEFAULT_PERMISSION_VIEWS = {
    "api.onboarding.views.OnboardingStepViewSet",
    "api.onboarding.views.TourAnalyticsViewSet",
    "api.onboarding.views.TourConfigViewSet",
    "api.users.views.UserView",
    "rest_framework.routers.APIRootView",
}


def _view_class(callback):
    cls = getattr(callback, "cls", None) or getattr(callback, "view_class", None)
    if cls is not None and issubclass(cls, APIView):
        return cls
    return None


def _walk(resolver):
    for p in resolver.url_patterns:
        if hasattr(p, "url_patterns"):
            yield from _walk(p)
        else:
            yield p.callback


def _sets_permissions(cls):
    # permission_classes still the APIView attribute object = never set by the view.
    if cls.permission_classes is not APIView.permission_classes:
        return True
    return cls.get_permissions is not APIView.get_permissions


def views_without_explicit_permissions():
    found = set()
    for callback in _walk(get_resolver()):
        cls = _view_class(callback)
        if cls is not None and not _sets_permissions(cls):
            found.add(f"{cls.__module__}.{cls.__qualname__}")
    return found


class ViewPermissionGuard(SimpleTestCase):
    def test_every_view_sets_permissions_or_is_reviewed(self):
        unreviewed = sorted(views_without_explicit_permissions() - REVIEWED_DEFAULT_PERMISSION_VIEWS)
        self.assertEqual(
            unreviewed,
            [],
            "These views use the default permission. Set permission_classes on them "
            "(or, after review, add them to REVIEWED_DEFAULT_PERMISSION_VIEWS).",
        )

    def test_allowlist_has_no_stale_entries(self):
        stale = sorted(REVIEWED_DEFAULT_PERMISSION_VIEWS - views_without_explicit_permissions())
        self.assertEqual(stale, [], "Remove these from the allowlist; they now set permissions.")
