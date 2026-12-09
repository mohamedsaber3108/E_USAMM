from django.urls import path

from . import views

app_name = "decks"

urlpatterns = [
    path("admin/decks/", views.AdminDeckListCreateView.as_view(), name="admin-list"),
    path("admin/decks/<int:pk>/", views.AdminDeckDetailView.as_view(), name="admin-detail"),
    path("admin/decks/<int:pk>/cards/", views.AdminDeckCardsView.as_view(), name="admin-cards"),
    path("admin/decks/<int:pk>/settings/", views.AdminDeckSettingsView.as_view(), name="admin-settings"),
    path("admin/decks/<int:pk>/notes/", views.AdminDeckNotesView.as_view(), name="admin-notes"),
    path("<int:pk>/", views.DeckReadView.as_view(), name="read"),
    path("<int:pk>/present/", views.DeckPresentView.as_view(), name="present"),
]
