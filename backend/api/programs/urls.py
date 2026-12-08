from django.urls import path

from . import views, views_admin, views_signup

app_name = "programs"

urlpatterns = [
    path("", views.ProgramListView.as_view(), name="list"),
    # Staff API (two segments, so it never meets the slug route).
    path("admin/programs/", views_admin.AdminProgramListCreateView.as_view(), name="admin-list"),
    path("admin/programs/<int:pk>/", views_admin.AdminProgramDetailView.as_view(), name="admin-detail"),
    path("admin/cohorts/<int:cohort_id>/signups/", views_signup.AdminCohortSignupsView.as_view(), name="admin-cohort-signups"),
    path("admin/cohorts/<int:cohort_id>/promote/", views_signup.AdminCohortPromoteView.as_view(), name="admin-cohort-promote"),
    path("admin/signups/<int:pk>/approve/", views_signup.AdminSignupApproveView.as_view(), name="admin-signup-approve"),
    path("admin/signups/<int:pk>/reject/", views_signup.AdminSignupRejectView.as_view(), name="admin-signup-reject"),
    # "me/" is declared before the slug route so it is never read as a slug.
    path("me/", views.MyProgramsView.as_view(), name="mine"),
    path("me/certificates/", views.MyCertificatesView.as_view(), name="my-certificates"),
    path("certificates/verify/<str:code>/", views.CertificateVerifyView.as_view(), name="certificate-verify"),
    path("<slug:slug>/", views.ProgramDetailView.as_view(), name="detail"),
    path("<slug:slug>/enroll/", views.ProgramEnrollView.as_view(), name="enroll"),
    path("<slug:slug>/sessions/", views.ProgramSessionsView.as_view(), name="sessions"),
    path("<slug:slug>/cohorts/<int:cohort_id>/signup/", views_signup.CohortSignupView.as_view(), name="cohort-signup"),
]
