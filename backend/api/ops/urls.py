from django.urls import path

from .views import ApprovalDecideView, ApprovalListView

# Mounted at api/v1/admin/approvals/ by config/urls.py.
urlpatterns = [
    path("", ApprovalListView.as_view(), name="admin-approvals"),
    path("<int:pk>/decide/", ApprovalDecideView.as_view(), name="admin-approval-decide"),
]
