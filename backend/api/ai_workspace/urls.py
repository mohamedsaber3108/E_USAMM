from django.urls import path
from .views import WorkspaceChatView, WorkspaceEvaluateView, WorkspaceHintView, WorkspaceHistoryView

urlpatterns = [
    path("<int:card_id>/chat/", WorkspaceChatView.as_view(), name="workspace-chat"),
    path("<int:card_id>/evaluate/", WorkspaceEvaluateView.as_view(), name="workspace-evaluate"),
    path("<int:card_id>/hint/", WorkspaceHintView.as_view(), name="workspace-hint"),
    path("<int:card_id>/history/", WorkspaceHistoryView.as_view(), name="workspace-history"),
]
