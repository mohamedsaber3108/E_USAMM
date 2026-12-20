"""WT-02a: SEO shell routes, mounted at seo/shell/ in config/urls.py."""
from django.urls import path

from . import seo_shell

urlpatterns = [
    path("", seo_shell.shell_home, name="seo-shell-home"),
    path("courses/<slug:slug>/", seo_shell.shell_course, name="seo-shell-course"),
    path("programs/<slug:slug>/", seo_shell.shell_program, name="seo-shell-program"),
    path("certificates/verify/<str:cert_id>/", seo_shell.shell_certificate, name="seo-shell-certificate"),
]
