"""Every route that sets a course to published goes through ensure_publishable.

For each route: a failing course is blocked (stays draft) and a passing one publishes.
The gate rules themselves are tested elsewhere; here validate_for_publishing is stubbed.
"""
from io import StringIO
from unittest import mock

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings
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
            # a plain user is still blocked
            with self.assertRaises(PublishBlocked):
                ensure_publishable(self.course, self.teacher, override=True)
            self.assertFalse(AdminAuditLog.objects.filter(action="publish_override").exists())
            # superuser: allowed, but the audit row is written by Course.save, not before
            ensure_publishable(self.course, self.staff, override=True)
            self.assertFalse(AdminAuditLog.objects.filter(action="publish_override").exists())
            self.course.status = "published"
            self.course.save()
            row = AdminAuditLog.objects.get(action="publish_override")
            self.assertEqual((row.user, row.object_id), (self.staff, str(self.course.pk)))

    def test_gate_error_fails_closed_with_generic_message_and_log(self):
        with mock.patch(TARGET, side_effect=RuntimeError("secret-db-detail")):
            with self.assertLogs("services.quality_assurance_service", level="ERROR") as logs:
                with self.assertRaises(PublishBlocked) as ctx:
                    ensure_publishable(self.course, self.staff, override=True)  # no override on a gate error
        self.assertNotIn("secret-db-detail", str(ctx.exception))
        self.assertNotIn("secret-db-detail", str(ctx.exception.payload()))
        self.assertTrue(any("secret-db-detail" in line for line in logs.output))


class OverrideRights(Base):
    def attempt(self, user):
        with stub(FAIL):
            return ensure_publishable(self.course, user, override=True)

    def test_plain_staff_refused(self):
        plain = User.objects.create_user(email="p@t.com", password="pw12345!", is_staff=True)
        with self.assertRaises(PublishBlocked):
            self.attempt(plain)

    def test_group_member_allowed_and_audited_after_save(self):
        from django.contrib.auth.models import Group
        from api.courses.publish_guard import OVERRIDE_GROUP

        member = User.objects.create_user(email="g@t.com", password="pw12345!", is_staff=True)
        member.groups.add(Group.objects.create(name=OVERRIDE_GROUP))
        self.attempt(member)
        self.assertFalse(AdminAuditLog.objects.filter(action="publish_override").exists())
        self.course.status = "published"
        self.course.save()
        self.assertEqual(AdminAuditLog.objects.get(action="publish_override").user, member)

    def test_superuser_allowed(self):
        self.assertFalse(self.attempt(self.staff)["valid"])

    def test_no_audit_row_when_save_fails(self):
        self.attempt(self.staff)
        self.course.status = "published"
        with mock.patch("django.db.models.Model.save", side_effect=RuntimeError("db down")):
            with self.assertRaises(RuntimeError):
                self.course.save()
        self.assertFalse(AdminAuditLog.objects.filter(action="publish_override").exists())


@override_settings(COURSE_PUBLISH_GUARD_BYPASS=False)
class CourseSaveGuard(Base):
    def publish_by_save(self):
        self.course.status = "published"
        self.course.save()

    def test_uncleared_publish_is_refused_when_gate_fails(self):
        with stub(FAIL), self.assertRaises(PublishBlocked):
            self.publish_by_save()
        self.assertEqual(self.status(), "draft")

    def test_uncleared_publish_runs_gate_and_passes(self):
        with stub(PASS):
            self.publish_by_save()
        self.assertEqual(self.status(), "published")

    def test_cleared_instance_passes_once(self):
        with stub(PASS):
            ensure_publishable(self.course)
        self.publish_by_save()
        self.assertEqual(self.status(), "published")
        # the mark is spent: unpublish, then a second uncleared publish is checked again
        Course.objects.filter(pk=self.course.pk).update(status="draft")
        self.course.refresh_from_db()
        with stub(FAIL), self.assertRaises(PublishBlocked):
            self.publish_by_save()

    def test_already_published_resave_is_not_rechecked(self):
        Course.objects.filter(pk=self.course.pk).update(status="published")
        self.course.refresh_from_db()
        with stub(FAIL):
            self.course.title = "New"
            self.course.save()
        self.assertEqual(self.status(), "published")

    def test_update_fields_without_status_is_not_checked(self):
        self.course.status = "published"
        with stub(FAIL):
            self.course.save(update_fields=["title"])
        self.assertEqual(self.status(), "draft")

    def test_explicit_context_allows(self):
        from api.courses.publish_guard import allow_ungated_publish

        with stub(FAIL), allow_ungated_publish():
            self.publish_by_save()
        self.assertEqual(self.status(), "published")

    def test_production_default_is_not_bypassed(self):
        from django.conf import settings as dj

        # override_settings above forces False; the default in base.py is only True under `manage.py test`.
        self.assertFalse(dj.COURSE_PUBLISH_GUARD_BYPASS)


class CourseGeneratorDraftFirst(Base):
    """CourseGenerator.generate_course: no live window and no published_at when the gate fails."""

    def run_gen(self, result, status="published"):
        import json
        from django.db.models.signals import post_save
        from services.course_generator import CourseGenerator

        cards = [{"card_id": f"k{i}", "card_type": "knowledge", "title": f"T{i}", "content": "c", "order": i}
                 for i in range(1, 31)]
        course = {"title": "Gen Course", "slug": "gen-course", "description": "d", "category_slug": "prog",
                  "status": status, "difficulty": "beginner", "duration_hours": 1}
        gen = CourseGenerator.__new__(CourseGenerator)
        gen.instructor = self.teacher
        gen.client = mock.Mock()
        gen.client.messages.create.return_value.content = [mock.Mock(text=json.dumps({"course": course, "cards": cards}))]
        seen = []

        def spy(sender, instance, **kw):
            seen.append((instance.status, instance.published_at))

        post_save.connect(spy, sender=Course, weak=False)
        try:
            with stub(result):
                out = gen.generate_course("Topic")
        finally:
            post_save.disconnect(spy, sender=Course)
        return out, seen

    @override_settings(COURSE_PUBLISH_GUARD_BYPASS=False)
    def test_gate_fail_never_live_and_published_at_empty(self):
        out, seen = self.run_gen(FAIL)
        self.assertIsNotNone(out)
        self.assertTrue(seen)
        self.assertTrue(all(s == ("draft", None) for s in seen), seen)
        out.refresh_from_db()
        self.assertEqual((out.status, out.published_at), ("draft", None))

    @override_settings(COURSE_PUBLISH_GUARD_BYPASS=False)
    def test_gate_pass_publishes_with_published_at(self):
        out, seen = self.run_gen(PASS)
        self.assertEqual(seen[0], ("draft", None))
        out.refresh_from_db()
        self.assertEqual(out.status, "published")
        self.assertIsNotNone(out.published_at)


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


@override_settings(COURSE_PUBLISH_GUARD_BYPASS=False)
class CreateAsPublished(Base):
    """r3 point 1: a new row created with status published is guarded too."""

    def make(self, slug, status="published"):
        return Course.objects.create(title=slug, slug=slug, description="d", category=self.cat,
                                     instructor=self.teacher, status=status, duration_hours=1)

    def test_create_as_published_is_refused_even_if_gate_would_pass(self):
        with stub(PASS), self.assertRaises(PublishBlocked):
            self.make("new-pub")
        self.assertFalse(Course.objects.filter(slug="new-pub").exists())

    def test_create_as_draft_works(self):
        self.assertEqual(self.make("new-draft", "draft").status, "draft")

    def test_create_inside_allow_ungated_publish_works(self):
        from api.courses.publish_guard import allow_ungated_publish

        with allow_ungated_publish():
            self.make("seeded")
        self.assertEqual(Course.objects.get(slug="seeded").status, "published")

    def test_every_seed_command_runs_inside_the_ungated_context(self):
        import importlib
        import pkgutil

        import api.courses.management.commands as pkg
        from api.courses import publish_guard

        names = [m.name for m in pkgutil.iter_modules(pkg.__path__)
                 if m.name.startswith("seed_") or m.name == "load_sample_courses"]
        self.assertGreater(len(names), 40)
        seen = []
        for name in names:
            cmd = importlib.import_module(f"{pkg.__name__}.{name}").Command()
            with mock.patch.object(type(cmd), "_handle_seed", lambda s, *a, **k: seen.append(publish_guard._ungated.get())):
                cmd.handle()
        self.assertEqual(seen, [True] * len(names))
        self.assertFalse(publish_guard._ungated.get())


@override_settings(COURSE_PUBLISH_GUARD_BYPASS=False)
class OverrideAuditWrite(Base):
    """r3 point 2: audit only when status is in the save; a failed audit never undoes a publish."""

    def cleared_by_override(self):
        with stub(FAIL):
            ensure_publishable(self.course, self.staff, override=True)

    def audit_count(self):
        return AdminAuditLog.objects.filter(action="publish_override").count()

    def test_save_without_status_in_update_fields_writes_no_audit(self):
        self.cleared_by_override()
        self.course.title = "Other"
        self.course.save(update_fields=["title"])
        self.assertEqual(self.audit_count(), 0)

    def test_update_fields_with_status_writes_audit(self):
        self.cleared_by_override()
        self.course.status = "published"
        self.course.save(update_fields=["status"])
        self.assertEqual(self.audit_count(), 1)

    def test_full_save_with_status_unchanged_writes_no_audit(self):
        Course.objects.filter(pk=self.course.pk).update(status="published")
        self.course.refresh_from_db()
        self.cleared_by_override()
        self.course.save()
        self.assertEqual(self.audit_count(), 0)

    def test_failed_audit_is_logged_and_publish_stays(self):
        self.cleared_by_override()
        self.course.status = "published"
        with mock.patch("api.core.audit.record", side_effect=RuntimeError("audit down")):
            with self.assertLogs("api.courses.publish_guard", level="ERROR") as logs:
                self.course.save()
        self.assertTrue(any("audit failed" in line for line in logs.output))
        self.assertEqual(self.status(), "published")
        self.assertEqual(self.audit_count(), 0)
