"""Hide the Django admin from everyone on the public internet.

/django-admin/ answers only when the request reaches the backend straight from
the server itself: REMOTE_ADDR is 127.0.0.1 or ::1 and there is no
X-Forwarded-For header (so it did not come through nginx). Everything else gets
a plain 404, which does not reveal that the URL exists. On the direct path,
Django admin stays superuser-only (admin.site.has_permission in config/urls.py),
so a superuser can sign in over an SSH or SSM port forward.
"""
from django.http import HttpResponseNotFound

PREFIX = "/django-admin/"
LOOPBACK = {"127.0.0.1", "::1"}


def is_direct_local(request):
    meta = request.META
    return meta.get("REMOTE_ADDR") in LOOPBACK and "HTTP_X_FORWARDED_FOR" not in meta


class HideDjangoAdminMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if path == PREFIX.rstrip("/") or path.startswith(PREFIX):
            if not is_direct_local(request):
                return HttpResponseNotFound("Not found")
        return self.get_response(request)
