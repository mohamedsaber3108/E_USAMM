from django.urls import path

from .admin_views import XPRuleDetailView, XPRuleListView

# Mounted at api/v1/admin/xp-rules/ by config/urls.py.
urlpatterns = [
    path("", XPRuleListView.as_view(), name="admin-xp-rules"),
    path("<int:pk>/", XPRuleDetailView.as_view(), name="admin-xp-rule"),
]
