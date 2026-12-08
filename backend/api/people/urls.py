from django.urls import path

from .views import ImportPreviewView

urlpatterns = [
    path("preview/", ImportPreviewView.as_view(), name="people-import-preview"),
]
