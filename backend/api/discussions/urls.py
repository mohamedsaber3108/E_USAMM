from django.urls import path

from . import views

app_name = "discussions"

urlpatterns = [
    path("lessons/<int:lesson_id>/threads/", views.LessonThreadsView.as_view(), name="lesson-threads"),
    path("threads/<int:pk>/", views.ThreadDetailView.as_view(), name="thread"),
    path("threads/<int:pk>/posts/", views.ThreadPostsView.as_view(), name="thread-posts"),
    path("threads/<int:pk>/report/", views.ThreadReportView.as_view(), name="thread-report"),
    path("posts/<int:pk>/", views.PostDetailView.as_view(), name="post"),
    path("posts/<int:pk>/accept/", views.PostAcceptView.as_view(), name="post-accept"),
    path("posts/<int:pk>/react/", views.PostReactView.as_view(), name="post-react"),
    path("posts/<int:pk>/report/", views.PostReportView.as_view(), name="post-report"),
    path("moderation/reports/", views.ModerationReportsView.as_view(), name="mod-reports"),
    path("moderation/reports/<int:pk>/hide/", views.ModerationHideView.as_view(), name="mod-hide"),
    path("moderation/reports/<int:pk>/dismiss/", views.ModerationDismissView.as_view(), name="mod-dismiss"),
]
