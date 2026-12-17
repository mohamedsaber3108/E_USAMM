from django.urls import path

from .views_instructor import (
    DashboardView, JoinView, RoundCloseView, RoundOpenView, RunCloseView, RunsView, TeachingNoteView,
)

# Mounted at simulations/sim/v2/instructor/ by the app urls.py (H5).
urlpatterns = [
    path('teaching-notes/<str:scenario>/', TeachingNoteView.as_view(), name='sim-instr-note'),
    path('runs/', RunsView.as_view(), name='sim-instr-runs'),
    path('runs/<int:pk>/dashboard/', DashboardView.as_view(), name='sim-instr-dashboard'),
    path('runs/<int:pk>/rounds/open/', RoundOpenView.as_view(), name='sim-instr-round-open'),
    path('runs/<int:pk>/rounds/close/', RoundCloseView.as_view(), name='sim-instr-round-close'),
    path('runs/<int:pk>/close/', RunCloseView.as_view(), name='sim-instr-close'),
    path('join/', JoinView.as_view(), name='sim-instr-join'),
]
