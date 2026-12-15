from django.urls import path

from .views_staff_sessions import StaffSessionEndView, StaffSessionListView

urlpatterns = [
    path("sessions/", StaffSessionListView.as_view(), name="admin-staff-sessions"),
    path("sessions/<int:pk>/end/", StaffSessionEndView.as_view(), name="admin-staff-session-end"),
]
