from django.urls import path

from . import views

urlpatterns = [
    path("studios/", views.StudioListView.as_view(), name="strategy-studio-list"),
    path("studios/<slug:kind>/evaluate/", views.StudioEvaluateView.as_view(), name="strategy-studio-evaluate"),
    path("attempts/", views.AttemptListView.as_view(), name="strategy-studio-attempts"),
]
