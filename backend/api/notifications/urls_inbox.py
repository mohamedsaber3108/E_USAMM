"""C5a inbox routes. Included once from notifications/urls.py. C5b adds its routes here. C6 adds the review routes."""
from django.urls import path

from .views_inbox import (
    InboxApproveView, InboxAssignView, InboxClassifyView, InboxDraftView, InboxEditView, InboxHandledView,
    InboxMessageDetailView, InboxMessageListView, InboxRejectView, InboxSyncView,
)

from .views_pools import MailboxPoolDetailView, MailboxPoolListView

urlpatterns = [
    path("admin/inbox/messages/", InboxMessageListView.as_view(), name="admin-inbox-messages"),
    path("admin/inbox/sync/", InboxSyncView.as_view(), name="admin-inbox-sync"),
    path("admin/inbox/messages/<int:pk>/", InboxMessageDetailView.as_view(), name="admin-inbox-message"),
    path("admin/inbox/messages/<int:pk>/draft/", InboxDraftView.as_view(), name="admin-inbox-draft"),
    path("admin/inbox/messages/<int:pk>/edit/", InboxEditView.as_view(), name="admin-inbox-edit"),
    path("admin/inbox/messages/<int:pk>/approve/", InboxApproveView.as_view(), name="admin-inbox-approve"),
    path("admin/inbox/messages/<int:pk>/reject/", InboxRejectView.as_view(), name="admin-inbox-reject"),
    path("admin/inbox/classify/", InboxClassifyView.as_view(), name="admin-inbox-classify"),
    path("admin/inbox/messages/<int:pk>/handled/", InboxHandledView.as_view(), name="admin-inbox-handled"),
    path("admin/inbox/messages/<int:pk>/assign/", InboxAssignView.as_view(), name="admin-inbox-assign"),
    path("admin/mailbox-pools/", MailboxPoolListView.as_view(), name="admin-mailbox-pools"),
    path("admin/mailbox-pools/<int:pk>/", MailboxPoolDetailView.as_view(), name="admin-mailbox-pool"),
]
