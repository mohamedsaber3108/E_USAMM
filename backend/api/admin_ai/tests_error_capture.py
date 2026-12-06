"""P09 A3: unhandled 5xx is stored once per group, with no bodies, cookies, headers or messages."""

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.test import Client, TestCase, override_settings
from django.urls import include, path
from rest_framework.test import APIClient

from api.admin_ai.models import ServerError

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"
SECRET = "super-secret-value-123"


def boom(request, pk=None):
    raise ValueError(f"leaky message {SECRET}")


def missing(request):
    raise Http404()


def denied(request):
    raise PermissionDenied()


urlpatterns = [
    path("boom/", boom),
    path("boom/<int:pk>/", boom),
    path("missing/", missing),
    path("denied/", denied),
    path("api/v1/admin/", include("api.admin_ai.urls")),
]


@override_settings(ROOT_URLCONF=__name__)
class ServerErrorCaptureTests(TestCase):
    def setUp(self):
        self.client = Client(raise_request_exception=False)

    def test_forced_500_creates_one_row(self):
        self.assertEqual(self.client.get("/boom/").status_code, 500)
        self.assertEqual(ServerError.objects.count(), 1)
        row = ServerError.objects.get()
        self.assertEqual(row.route, "boom/")
        self.assertEqual(row.status_code, 500)
        self.assertEqual(row.exception_type, "ValueError")
        self.assertEqual(row.count, 1)

    def test_repeat_increments_count(self):
        for _ in range(3):
            self.client.get("/boom/")
        row = ServerError.objects.get()
        self.assertEqual(row.count, 3)
        self.assertGreaterEqual(row.last_seen, row.first_seen)

    def test_ids_in_route_do_not_split_groups(self):
        self.client.get("/boom/1/")
        self.client.get("/boom/2/")
        row = ServerError.objects.get()
        self.assertEqual(row.count, 2)
        self.assertNotIn("1", row.route.replace("<n>", ""))

    def test_no_secrets_bodies_or_headers_stored(self):
        self.client.cookies["sessionid"] = SECRET
        self.client.post(
            "/boom/?token=" + SECRET,
            data={"password": SECRET},
            HTTP_AUTHORIZATION="Bearer " + SECRET,
        )
        row = ServerError.objects.get()
        stored = " ".join(str(getattr(row, f.name)) for f in ServerError._meta.fields)
        self.assertNotIn(SECRET, stored)
        self.assertNotIn("leaky", stored)

    def test_404_and_403_are_not_captured(self):
        self.client.get("/missing/")
        self.client.get("/denied/")
        self.assertEqual(ServerError.objects.count(), 0)

    def test_capture_failure_does_not_change_response(self):
        from unittest import mock

        with mock.patch("api.admin_ai.error_capture.record_server_error", side_effect=RuntimeError("db down")):
            self.assertEqual(self.client.get("/boom/").status_code, 500)


@override_settings(ROOT_URLCONF=__name__)
class ServerErrorListTests(TestCase):
    URL = "/api/v1/admin/server-errors/"

    def setUp(self):
        self.staff = User.objects.create_user(email="s@t.com", password=PASSWORD, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        Client(raise_request_exception=False).get("/boom/")
        self.api = APIClient()

    def test_staff_only(self):
        self.assertIn(self.api.get(self.URL).status_code, (401, 403))
        self.api.force_authenticate(self.learner)
        self.assertEqual(self.api.get(self.URL).status_code, 403)

    def test_staff_sees_rows_without_message(self):
        self.api.force_authenticate(self.staff)
        res = self.api.get(self.URL)
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["count"], 1)
        item = body["results"][0]
        self.assertEqual(item["exception_type"], "ValueError")
        self.assertNotIn(SECRET, str(body))
