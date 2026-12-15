"""Mounted at /api/v1/admin/access/ (config/urls.py, before the broad admin include)."""
from django.urls import path

from . import views, views_directory

app_name = "access"

urlpatterns = [
    path("roles/", views.RoleListView.as_view(), name="roles"),
    path("roles/compare/", views.RoleCompareView.as_view(), name="roles-compare"),
    path("roles/<int:pk>/", views.RoleDetailView.as_view(), name="role-detail"),
    path("roles/<int:pk>/clone/", views.RoleCloneView.as_view(), name="role-clone"),
    path("roles/<int:pk>/assign/", views.RoleAssignView.as_view(), name="role-assign"),
    path("roles/<int:pk>/unassign/", views.RoleUnassignView.as_view(), name="role-unassign"),
    path("permissions/", views.PermissionListView.as_view(), name="permissions"),
    path("directory/", views_directory.DirectoryListView.as_view(), name="directory"),
    path("directory/<int:pk>/", views_directory.DirectoryDetailView.as_view(), name="directory-detail"),
    path("directory/<int:pk>/reveal/", views_directory.DirectoryRevealView.as_view(), name="directory-reveal"),
]
