from django.urls import path

from . import views

app_name = "programs"

urlpatterns = [
    path("", views.ProgramListView.as_view(), name="list"),
    # "me/" is declared before the slug route so it is never read as a slug.
    path("me/", views.MyProgramsView.as_view(), name="mine"),
    path("me/certificates/", views.MyCertificatesView.as_view(), name="my-certificates"),
    path("certificates/verify/<str:code>/", views.CertificateVerifyView.as_view(), name="certificate-verify"),
    path("<slug:slug>/", views.ProgramDetailView.as_view(), name="detail"),
    path("<slug:slug>/enroll/", views.ProgramEnrollView.as_view(), name="enroll"),
    path("<slug:slug>/sessions/", views.ProgramSessionsView.as_view(), name="sessions"),
]
