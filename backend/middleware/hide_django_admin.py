"""Hide the Django admin: anyone but an active superuser gets a plain 404.

A login page or a 403 would reveal that the URL exists. Superusers who are
already signed in (session) keep access for emergencies. Must run after
AuthenticationMiddleware.
"""
from django.http import HttpResponseNotFound

PREFIX = "/django-admin/"


class HideDjangoAdminMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if path == PREFIX.rstrip("/") or path.startswith(PREFIX):
            user = getattr(request, "user", None)
            if not (user is not None and user.is_active and user.is_superuser):
                return HttpResponseNotFound("Not found")
        return self.get_response(request)
