from django.urls import path
from .views import ExecuteCodeView, SupportedLanguagesView

urlpatterns = [
    path("execute/", ExecuteCodeView.as_view(), name="sandbox-execute"),
    path("languages/", SupportedLanguagesView.as_view(), name="sandbox-languages"),
]
