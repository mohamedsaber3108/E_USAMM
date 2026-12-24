"""Every GET route answers a visitor, a learner and a staff user without a server error.

Views that name a model field that does not exist pass import and unit tests, then answer 500 on
every call. This sweep found five of them, so it stays.
"""

import logging
import re
import uuid

from django.db import transaction
from django.test import TestCase, override_settings
from django.urls import get_resolver
from rest_framework.test import APIClient

from api.courses.models import Card, Course, CourseCategory, CourseEnrollment, CourseModule, Lesson
from api.users.models import User

# 503 is a deliberate "this service is switched off" answer.
ALLOWED = {503}
# dj-rest-auth placeholders: named URLs that exist only so its emails can be built, with no template.
THIRD_PARTY = "auth/register/account-"


def _routes(resolver, prefix=""):
    for p in resolver.url_patterns:
        full = prefix + str(p.pattern)
        if hasattr(p, "url_patterns"):
            yield from _routes(p, full)
        else:
            yield full


def _fill(route, pk):
    url = re.sub(r"<int:[^>]+>", str(pk), route)
    url = re.sub(r"<uuid:[^>]+>", str(uuid.UUID(int=1)), url)
    url = re.sub(r"<(?:str|slug):slug>", "smoke-0", url)
    url = re.sub(r"<[^>]*>", "x", re.sub(r"\(\?P<(\w+)>[^)]*\)", lambda m: "smoke-0" if "slug" in m[1] else str(pk), url))
    return "/" + url.replace("^", "").replace("$", "").replace("\\Z", "").replace("\\", "")


@override_settings(RATELIMIT_ENABLE=False)
class GetSmokeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user(email="smoke-learner@example.com", password="Smoke-pass-1!")
        cls.staff = User.objects.create_superuser(email="smoke-staff@example.com", password="Smoke-pass-1!")
        category = CourseCategory.objects.create(name="Programming", slug="smoke-programming")
        for i in range(3):
            course = Course.objects.create(
                title=f"Smoke {i}", slug=f"smoke-{i}", category=category, status="published",
                difficulty="beginner", duration_hours=2, instructor=cls.staff,
            )
            module = CourseModule.objects.create(course=course, title="M", position=1)
            lesson = Lesson.objects.create(module=module, title="L", position=1)
            for n, kind in enumerate(("knowledge", "quiz", "action")):
                Card.objects.create(
                    course=course, card_id=f"smoke-{i}-{n}", card_type=kind, title=kind, content="x",
                    details={"options": ["a", "b"], "correctAnswer": 0}, lesson=lesson, order=n,
                )
        cls.course = Course.objects.get(slug="smoke-0")
        CourseEnrollment.objects.create(user=cls.learner, course=cls.course)

    def test_no_get_route_answers_500(self):
        logging.disable(logging.CRITICAL)
        self.addCleanup(logging.disable, logging.NOTSET)
        broken, checked = [], 0
        for route in _routes(get_resolver()):
            if not re.match(r"\^?api/v1/", route) or "schema" in route or "format" in route or THIRD_PARTY in _fill(route, 1):
                continue
            url = _fill(route, self.course.pk)
            checked += 1
            for who, user in (("visitor", None), ("learner", self.learner), ("staff", self.staff)):
                client = APIClient(raise_request_exception=False)
                if user:
                    client.force_authenticate(user)
                with transaction.atomic():
                    response = client.get(url)
                    transaction.set_rollback(True)
                if response.status_code >= 500 and response.status_code not in ALLOWED:
                    info = getattr(response, "exc_info", None)
                    broken.append(f"{who} {url} {info[1] if info else response.status_code}"[:220])
        self.assertGreater(checked, 500)
        self.assertEqual(broken, [])
