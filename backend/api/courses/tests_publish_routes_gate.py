"""Every route that sets a course to published goes through ensure_publishable.

For each route: a failing course is blocked (stays draft) and a passing one publishes.
The gate rules themselves are tested elsewhere; here validate_for_publishing is stubbed.
"""
from io import StringIO
from unittest import mock

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory, TestCase
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseCategory, CourseRequest, Domain
from services.quality_assurance_service import PublishBlocked, ensure_publishable

User = get_user_model()
TARGET = "services.quality_assurance_service.QualityAssuranceService.validate_for_publishing"
FAIL = {"valid": False, "blocking_issues": ["only 3 cards"], "warnings": ["w"]}
PASS = {"valid": True, "blocking_issues": [], "warnings": []}


def stub(result):
    return mock.patch(TARGET, new=lambda self, course: result)


class Base(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        self.cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.teacher = User.objects.create_user(email="t@t.com", password="pw12345!")
        self.staff = User.objects.create_user(email="s@t.com", password="pw12345!", is_staff=True, is_superuser=True)
        self.course = Course.objects.create(title="Py", slug="py", description="d", category=self.cat,
                                            instructor=self.teacher, status="draft", duration_hours=1)

    def status(self):
        self.course.refresh_from_db()
        return self.course.status


class GateFunction(Base):
    def test_blocked_passes_and_override(self):
        with stub(PASS):
            self.assertTrue(ensure_publishable(self.course)["valid"])
        with stub(FAIL):
            with self.assertRaises(PublishBlocked) as ctx:
                ensure_publishable(self.course)
            self.assertEqual(ctx.exception.payload()["blocking_issues"], ["only 3 cards"])
            # override needs staff, and a non-staff actor is still blocked
            with self.assertRaises(PublishBlocked):
                ensure_publishable(self.course, self.teacher, override=True)
            self.assertFalse(AdminAuditLog.objects.filter(action="publish_override").exists())
            ensure_publishable(self.course, self.staff, override=True)
            row = AdminAuditLog.objects.get(action="publish_override")
            self.assertEqual((row.user, row.object_id), (self.staff, str(self.course.pk)))

    def test_gate_error_fails_closed(self):
        with mock.patch(TARGET, side_effect=RuntimeError("boom")):
            with self.assertRaises(PublishBlocked):
                ensure_publishable(self.course)


class AdminStatusApi(Base):
    def post(self):
        c = APIClient()
        c.force_authenticate(self.staff)
        return c.post(f"/api/v1/admin/courses/{self.course.pk}/status/", {"status": "published"}, format="json")

    def test_blocked_400_with_details(self):
        with stub(FAIL):
            r = self.post()
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["quality_gate"]["blocking_issues"], ["only 3 cards"])
        self.assertEqual(self.status(), "draft")

    def test_passing_publishes(self):
        with stub(PASS):
            self.assertEqual(self.post().status_code, 200)
        self.assertEqual(self.status(), "published")


class AiGenerateApi(Base):
    def post(self, **extra):
        c = APIClient()
        c.force_authenticate(self.staff)
        gen = mock.Mock()
        gen.generate_course.return_value = {}
        gen.create_course_in_database.return_value = self.course
        # Called on the view directly: the router's courses/<slug>/ route shadows
        # /courses/generate-ai/ (405 on POST). Reported in the RESULT file, not changed here.
        from rest_framework.test import APIRequestFactory, force_authenticate
        from api.courses.views_ai_generator import AIGenerateCourseView

        request = APIRequestFactory().post(
            "/", {"title": "T", "description": "D", "publish": True, **extra}, format="json")
        force_authenticate(request, user=self.staff)
        with mock.patch("api.courses.views_ai_generator.get_enhanced_generator", return_value=gen):
            return AIGenerateCourseView.as_view()(request)

    def test_blocked_400_with_details(self):
        with stub(FAIL):
            r = self.post()
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["quality_gate"]["blocking_issues"], ["only 3 cards"])
        self.assertEqual(self.status(), "draft")

    def test_force_by_staff_publishes_and_is_audited(self):
        with stub(FAIL):
            r = self.post(force=True)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.status(), "published")
        self.assertTrue(AdminAuditLog.objects.filter(action="publish_override").exists())

    def test_passing_publishes(self):
        with stub(PASS):
            self.assertEqual(self.post().status_code, 201)
        self.assertEqual(self.status(), "published")


class CourseAdminBulkAction(Base):
    def run_action(self):
        from api.courses.admin import CourseAdmin

        request = RequestFactory().post("/")
        request.user = self.staff
        admin = CourseAdmin(Course, AdminSite())
        admin.message_user = mock.Mock()
        admin.publish_courses(request, Course.objects.filter(pk=self.course.pk))
        return admin.message_user

    def test_blocked_is_skipped_with_message(self):
        with stub(FAIL):
            msg = self.run_action()
        self.assertEqual(self.status(), "draft")
        self.assertIn("only 3 cards", msg.call_args_list[0].args[1])

    def test_passing_publishes(self):
        with stub(PASS):
            self.run_action()
        self.assertEqual(self.status(), "published")


class CourseRequestAdminAction(Base):
    def run_action(self):
        from api.courses.admin import CourseRequestAdmin

        req = CourseRequest.objects.create(title="Py", category=self.cat, reason="r", requested_by=self.staff,
                                           status="generated", generated_course=self.course)
        request = RequestFactory().post("/")
        request.user = self.staff
        admin = CourseRequestAdmin(CourseRequest, AdminSite())
        admin.message_user = mock.Mock()
        admin.publish_generated_courses(request, CourseRequest.objects.filter(pk=req.pk))
        return admin.message_user

    def test_blocked_is_skipped_with_message(self):
        with stub(FAIL):
            msg = self.run_action()
        self.assertEqual(self.status(), "draft")
        self.assertIn("only 3 cards", msg.call_args_list[0].args[1])

    def test_passing_publishes(self):
        with stub(PASS):
            self.run_action()
        self.assertEqual(self.status(), "published")


class CourseAdminPlainStatusEdit(Base):
    def save(self):
        from api.courses.admin import CourseAdmin

        request = RequestFactory().post("/")
        request.user = self.staff
        admin = CourseAdmin(Course, AdminSite())
        admin.message_user = mock.Mock()
        form = mock.Mock(changed_data=["status"])
        self.course.status = "published"
        admin.save_model(request, self.course, form, True)

    def test_blocked_stays_draft(self):
        with stub(FAIL):
            self.save()
        self.assertEqual(self.status(), "draft")

    def test_passing_publishes(self):
        with stub(PASS):
            self.save()
        self.assertEqual(self.status(), "published")


class GenerateCourseAiCommand(Base):
    def run_cmd(self):
        gen = mock.Mock()
        gen.generate_course.return_value = {"course": {}, "cards": []}
        gen.create_course_in_database.return_value = self.course
        out = StringIO()
        with mock.patch("api.courses.management.commands.generate_course_ai.get_enhanced_generator", return_value=gen):
            call_command("generate_course_ai", "T", "D", "--publish", stdout=out)
        return out.getvalue()

    def test_blocked_prints_and_skips(self):
        with stub(FAIL):
            out = self.run_cmd()
        self.assertIn("only 3 cards", out)
        self.assertEqual(self.status(), "draft")

    def test_passing_publishes(self):
        with stub(PASS):
            self.run_cmd()
        self.assertEqual(self.status(), "published")


class AdminAiAutoPublish(Base):
    def run_plan(self):
        from api.admin_ai.views import AdminAIChatView

        gen = mock.Mock()
        gen.generate_course.return_value = {}
        gen.create_course_in_database.return_value = self.course
        settings_service = mock.Mock()
        settings_service.get_publish_mode.return_value = "auto"
        plan = {"plan_id": "p1", "params": {"title": "T"}}
        with mock.patch("services.enhanced_course_generator.get_enhanced_generator", return_value=gen), \
                mock.patch("services.admin_settings_service.get_admin_settings_service", return_value=settings_service):
            return AdminAIChatView()._execute_course_plan(plan, self.staff)

    def test_blocked_stays_draft(self):
        with stub(FAIL):
            self.run_plan()
        self.assertEqual(self.status(), "draft")

    def test_passing_publishes(self):
        with stub(PASS):
            self.run_plan()
        self.assertEqual(self.status(), "published")


class PublishTask(Base):
    def test_blocked_stays_draft(self):
        from tasks.course_generation_tasks import publish_generated_course

        with stub(FAIL):
            r = publish_generated_course(self.course.pk)
        self.assertFalse(r["success"])
        self.assertEqual(self.status(), "draft")

    def test_passing_publishes(self):
        from tasks.course_generation_tasks import publish_generated_course

        with stub(PASS):
            self.assertTrue(publish_generated_course(self.course.pk)["success"])
        self.assertEqual(self.status(), "published")


class ContentPipelinePublish(Base):
    def test_blocked_raises_and_stays_draft(self):
        from api.core.engines.content import ContentPipeline

        with stub(FAIL), mock.patch("api.core.engines.content.EventBus"):
            with self.assertRaises(PublishBlocked):
                ContentPipeline("course").publish(self.course)
        self.assertEqual(self.status(), "draft")

    def test_passing_publishes(self):
        from api.core.engines.content import ContentPipeline

        with stub(PASS), mock.patch("api.core.engines.content.EventBus"):
            ContentPipeline("course").publish(self.course)
        self.assertEqual(self.status(), "published")
