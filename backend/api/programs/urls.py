from django.urls import path

from . import views, views_admin, views_roster

app_name = "programs"

urlpatterns = [
    path("", views.ProgramListView.as_view(), name="list"),
    # Staff API (two segments, so it never meets the slug route).
    path("admin/programs/", views_admin.AdminProgramListCreateView.as_view(), name="admin-list"),
    path("admin/programs/<int:pk>/", views_admin.AdminProgramDetailView.as_view(), name="admin-detail"),
    # P19-A4 cohort roster (staff, flag PROGRAMS_COHORTS_ENABLED).
    path("admin/cohorts/<int:pk>/roster/", views_roster.CohortRosterView.as_view(), name="admin-roster"),
    path("admin/cohorts/<int:pk>/roster/import/", views_roster.CohortRosterImportView.as_view(), name="admin-roster-import"),
    path("admin/cohorts/<int:pk>/roster/<int:user_id>/", views_roster.CohortRosterMemberView.as_view(), name="admin-roster-member"),
    path("admin/cohorts/<int:pk>/roster/<int:user_id>/move/", views_roster.CohortRosterMoveView.as_view(), name="admin-roster-move"),
    # "me/" is declared before the slug route so it is never read as a slug.
    path("me/", views.MyProgramsView.as_view(), name="mine"),
    path("me/certificates/", views.MyCertificatesView.as_view(), name="my-certificates"),
    path("certificates/verify/<str:code>/", views.CertificateVerifyView.as_view(), name="certificate-verify"),
    path("<slug:slug>/", views.ProgramDetailView.as_view(), name="detail"),
    path("<slug:slug>/enroll/", views.ProgramEnrollView.as_view(), name="enroll"),
    path("<slug:slug>/sessions/", views.ProgramSessionsView.as_view(), name="sessions"),
]
