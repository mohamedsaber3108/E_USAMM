"""C5a inbox routes. Included once from notifications/urls.py. C5b adds its routes here."""
from django.urls import path

from .views_inbox import InboxMessageListView, InboxSyncView

urlpatterns = [
    path("admin/inbox/messages/", InboxMessageListView.as_view(), name="admin-inbox-messages"),
    path("admin/inbox/sync/", InboxSyncView.as_view(), name="admin-inbox-sync"),
]
