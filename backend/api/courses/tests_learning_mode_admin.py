"""O19-3.2b follow-up: staff can switch a course between browse and guided, audited."""

from unittest import mock

from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseCategory, Domain

User = get_user_model()


class LearningModeBase(TestCase):
    """Shared fixture only (no tests), so subclasses do not rerun tests."""

    def setUp(self):
        cache.clear()
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.teacher = User.objects.create_user(email="t@t.com", password="pw12345!")
        from django.contrib.auth.models import Permission

        self.staff = User.objects.create_user(email="s@t.com", password="pw12345!", is_staff=True)
        self.staff.user_permissions.add(Permission.objects.get(codename="change_course", content_type__app_label="courses"))
        self.plain_staff = User.objects.create_user(email="p@t.com", password="pw12345!", is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password="pw12345!")
        self.course = Course.objects.create(title="Py", slug="py", description="d", category=cat,
                                            instructor=self.teacher, status="draft", duration_hours=1)
        self.url = f"/api/v1/admin/courses/{self.course.pk}/learning-mode/"

    def as_user(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c


class LearningModeAdmin(LearningModeBase):
    def test_staff_switch_a_draft_to_guided_and_it_is_audited(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.get(self.url).data["learning_mode"], "browse")
        r = c.patch(self.url, {"learning_mode": "guided"}, format="json")
        self.assertEqual((r.status_code, r.data["learning_mode"]), (200, "guided"))
        self.course.refresh_from_db()
        self.assertEqual(self.course.learning_mode, "guided")
        row = AdminAuditLog.objects.get(model_name="Course")
        self.assertEqual((row.user, row.object_id, row.changes),
                         (self.staff, str(self.course.pk), {"learning_mode": {"from": "browse", "to": "guided"}}))

    def test_the_same_mode_again_writes_no_audit_row(self):
        c = self.as_user(self.staff)
        c.patch(self.url, {"learning_mode": "browse"}, format="json")
        self.assertFalse(AdminAuditLog.objects.filter(model_name="Course").exists())

    def test_bad_values_are_400(self):
        c = self.as_user(self.staff)
        for value in ("locked", "", None, 1, ["guided"]):
            self.assertEqual(c.patch(self.url, {"learning_mode": value}, format="json").status_code, 400, value)
        self.assertEqual(c.patch(self.url, ["guided"], format="json").status_code, 400)

    def test_learners_and_strangers_are_refused(self):
        self.assertEqual(self.as_user(self.learner).patch(self.url, {"learning_mode": "guided"}, format="json").status_code, 403)
        self.assertEqual(APIClient().patch(self.url, {"learning_mode": "guided"}, format="json").status_code, 401)
        self.course.refresh_from_db()
        self.assertEqual(self.course.learning_mode, "browse")

    def test_unknown_course_is_404(self):
        self.assertEqual(self.as_user(self.staff).get("/api/v1/admin/courses/999999/learning-mode/").status_code, 404)

    def test_a_failed_audit_write_rolls_the_change_back(self):
        c = self.as_user(self.staff)
        c.raise_request_exception = False
        with mock.patch("api.courses.views_learning_mode.record", side_effect=RuntimeError("audit down")):
            self.assertEqual(c.patch(self.url, {"learning_mode": "guided"}, format="json").status_code, 500)
        self.course.refresh_from_db()
        self.assertEqual(self.course.learning_mode, "browse")

    def test_django_admin_form_shows_and_filters_the_mode(self):
        admin = site._registry[Course]
        fields = [f for _name, opts in admin.fieldsets for f in opts["fields"]]
        self.assertIn("learning_mode", fields)
        self.assertIn("learning_mode", admin.list_filter)

    def test_plain_staff_can_read_but_not_change(self):
        c = self.as_user(self.plain_staff)
        self.assertEqual(c.get(self.url).status_code, 200)
        self.assertEqual(c.patch(self.url, {"learning_mode": "guided"}, format="json").status_code, 403)
        self.course.refresh_from_db()
        self.assertEqual(self.course.learning_mode, "browse")
        self.assertFalse(AdminAuditLog.objects.filter(model_name="Course").exists())

    def test_a_superuser_can_change_without_the_model_permission(self):
        root = User.objects.create_user(email="r@t.com", password="pw12345!", is_staff=True, is_superuser=True)
        self.assertEqual(self.as_user(root).patch(self.url, {"learning_mode": "guided"}, format="json").status_code, 200)

    def test_switching_to_guided_keeps_done_cards_open_and_locks_the_rest(self):
        from api.courses.guided import guided_state
        from api.courses.models import Card, CardProgress, CourseEnrollment

        cards = [Card.objects.create(course=self.course, card_id=f"c{i}", card_type="knowledge",
                                     title=f"C{i}", content="x", order=i) for i in range(4)]
        enrollment = CourseEnrollment.objects.create(user=self.learner, course=self.course)
        CardProgress.objects.create(enrollment=enrollment, card=cards[2], is_completed=True)  # skipped ahead in browse
        self.as_user(self.staff).patch(self.url, {"learning_mode": "guided"}, format="json")
        self.course.refresh_from_db()
        state = guided_state(self.course, enrollment, user=self.learner)
        self.assertNotIn(cards[2].id, state.locked)  # done card stays open
        self.assertNotIn(cards[0].id, state.locked)  # the next card is open
        self.assertEqual(state.locked, {cards[1].id, cards[3].id})


class AdminCourseListAndStatus(LearningModeBase):
    """Repair of /admin/courses: a staff list with drafts, and a publish switch that works."""

    def test_the_list_shows_drafts_with_mode_and_status(self):
        r = self.as_user(self.plain_staff).get("/api/v1/admin/courses/")
        self.assertEqual(r.status_code, 200)
        row = next(x for x in r.data["results"] if x["id"] == self.course.pk)
        self.assertEqual((row["status"], row["is_published"], row["learning_mode"]), ("draft", False, "browse"))
        self.assertEqual(self.as_user(self.plain_staff).get("/api/v1/admin/courses/?status=published").data["count"], 0)
        self.assertEqual(self.as_user(self.plain_staff).get("/api/v1/admin/courses/?status=nope").status_code, 400)
        self.assertEqual(self.as_user(self.plain_staff).get("/api/v1/admin/courses/?search=py").data["count"], 1)

    def test_learners_cannot_list(self):
        self.assertEqual(self.as_user(self.learner).get("/api/v1/admin/courses/").status_code, 403)
        self.assertEqual(APIClient().get("/api/v1/admin/courses/").status_code, 401)

    @mock.patch("services.quality_assurance_service.QualityAssuranceService.validate_for_publishing",
                new=lambda self, course: {"valid": True, "blocking_issues": [], "warnings": []})
    def test_publish_sets_the_date_once_and_is_audited(self):
        url = f"/api/v1/admin/courses/{self.course.pk}/status/"
        c = self.as_user(self.staff)
        r = c.post(url, {"status": "published"}, format="json")
        self.assertEqual((r.status_code, r.data["is_published"]), (200, True))
        self.course.refresh_from_db()
        first = self.course.published_at
        self.assertIsNotNone(first)
        c.post(url, {"status": "draft"}, format="json")
        c.post(url, {"status": "published"}, format="json")
        self.course.refresh_from_db()
        self.assertEqual((self.course.status, self.course.published_at), ("published", first))
        rows = AdminAuditLog.objects.filter(model_name="Course", action="update")
        self.assertEqual([r.changes["status"]["to"] for r in rows.order_by("id")], ["published", "draft", "published"])

    def test_plain_staff_cannot_publish_and_bad_status_is_400(self):
        url = f"/api/v1/admin/courses/{self.course.pk}/status/"
        self.assertEqual(self.as_user(self.plain_staff).post(url, {"status": "published"}, format="json").status_code, 403)
        for value in ("archived", "", None, ["published"]):
            self.assertEqual(self.as_user(self.staff).post(url, {"status": value}, format="json").status_code, 400, value)
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, "draft")


class JudgesFollowUps(LearningModeBase):
    """#78 judges and #79 review follow-ups."""

    def test_guided_back_to_browse_opens_every_card(self):
        from api.courses.guided import guided_state
        from api.courses.models import Card, CourseEnrollment

        for i in range(3):
            Card.objects.create(course=self.course, card_id=f"g{i}", card_type="knowledge", title=f"G{i}", content="x", order=i)
        enrollment = CourseEnrollment.objects.create(user=self.learner, course=self.course)
        c = self.as_user(self.staff)
        c.patch(self.url, {"learning_mode": "guided"}, format="json")
        self.course.refresh_from_db()
        self.assertEqual(len(guided_state(self.course, enrollment, user=self.learner).locked), 2)
        c.patch(self.url, {"learning_mode": "browse"}, format="json")
        self.course.refresh_from_db()
        self.assertEqual(guided_state(self.course, enrollment, user=self.learner).locked, set())

    def test_an_inactive_staff_member_with_the_permission_cannot_change(self):
        self.staff.is_active = False
        self.staff.save()
        r = self.as_user(self.staff).patch(self.url, {"learning_mode": "guided"}, format="json")
        self.assertIn(r.status_code, (401, 403))
        self.course.refresh_from_db()
        self.assertEqual(self.course.learning_mode, "browse")

    def test_non_staff_with_the_permission_cannot_change(self):
        from django.contrib.auth.models import Permission

        self.learner.user_permissions.add(Permission.objects.get(codename="change_course", content_type__app_label="courses"))
        self.assertEqual(self.as_user(self.learner).patch(self.url, {"learning_mode": "guided"}, format="json").status_code, 403)

    def test_an_archived_course_is_not_published_from_the_page(self):
        self.course.status = "archived"
        self.course.save()
        r = self.as_user(self.staff).post(f"/api/v1/admin/courses/{self.course.pk}/status/", {"status": "published"}, format="json")
        self.assertEqual((r.status_code, r.data["code"]), (409, "archived"))
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, "archived")

    def test_unknown_course_is_404_on_status(self):
        c = self.as_user(self.staff)
        self.assertEqual(c.post("/api/v1/admin/courses/999999/status/", {"status": "published"}, format="json").status_code, 404)
        self.assertEqual(c.patch("/api/v1/admin/courses/999999/learning-mode/", {"learning_mode": "guided"}, format="json").status_code, 404)

    @mock.patch("services.quality_assurance_service.QualityAssuranceService.validate_for_publishing",
                new=lambda self, course: {"valid": True, "blocking_issues": [], "warnings": []})
    def test_a_failed_audit_write_rolls_back_a_publish(self):
        c = self.as_user(self.staff)
        c.raise_request_exception = False
        with mock.patch("api.courses.views_learning_mode.record", side_effect=RuntimeError("audit down")):
            r = c.post(f"/api/v1/admin/courses/{self.course.pk}/status/", {"status": "published"}, format="json")
        self.assertEqual(r.status_code, 500)
        self.course.refresh_from_db()
        self.assertEqual((self.course.status, self.course.published_at), ("draft", None))
