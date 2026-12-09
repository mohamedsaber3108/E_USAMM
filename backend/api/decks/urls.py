from django.urls import path

from . import views, views_ai

app_name = "decks"

urlpatterns = [
    path("admin/decks/", views.AdminDeckListCreateView.as_view(), name="admin-list"),
    path("admin/decks/<int:pk>/", views.AdminDeckDetailView.as_view(), name="admin-detail"),
    path("admin/decks/<int:pk>/cards/", views.AdminDeckCardsView.as_view(), name="admin-cards"),
    path("admin/decks/<int:pk>/settings/", views.AdminDeckSettingsView.as_view(), name="admin-settings"),
    path("admin/decks/<int:pk>/notes/", views.AdminDeckNotesView.as_view(), name="admin-notes"),
    path("admin/decks/<int:pk>/approve/", views_ai.AdminDeckApproveView.as_view(), name="admin-approve"),
    path("<int:pk>/build/", views_ai.DeckBuildView.as_view(), name="build"),
    path("<int:pk>/tools/<str:action>/", views_ai.DeckToolView.as_view(), name="tool"),
    path("<int:pk>/rehearsal/", views_ai.DeckRehearsalView.as_view(), name="rehearsal"),
    path("<int:pk>/run-of-show/", views_ai.DeckRunOfShowView.as_view(), name="run-of-show"),
    path("<int:pk>/", views.DeckReadView.as_view(), name="read"),
    path("<int:pk>/present/", views.DeckPresentView.as_view(), name="present"),
]
