"""P10 T1: program models, constraints, flag, migrations."""
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib import admin as django_admin
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from api.courses.models import Course, CourseCategory, Domain
from api.programs.flags import programs_enabled
from api.programs.models import Program, ProgramEnrollment, ProgramItem
from api.simulations.models import SimulationTemplate

User = get_user_model()


class Base(TestCase):
    def setUp(self):
        # No Redis in tests: Course post_save signals enqueue jobs.
        p = patch("django_rq.get_queue")
        p.start()
        self.addCleanup(p.stop)
        self.user = User.objects.create_user(email="l@t.com", password="Str0ng-Test-Pass!42")
        self.other = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        # Every program enrolment is 18+ gated (RQ-019), so the learner has confirmed already.
        self.user.profile.age_confirmed_at = timezone.now()
        self.user.profile.save(update_fields=["age_confirmed_at"])
        domain = Domain.objects.create(name="Technology", slug="technology", icon="x")
        cat = CourseCategory.objects.create(name="Tech", slug="tech", domain=domain)
        self.courses = [
            Course.objects.create(
                title=f"C{i}", slug=f"c{i}", description="d", category=cat,
                instructor=self.user, status="published", duration_hours=1,
                pricing_type="one_time", price=Decimal("250"), currency="EGP",
            )
            for i in range(3)
        ]
        self.sim = SimulationTemplate.objects.create(title="S", slug="s", description="d")
        self.program = Program.objects.create(slug="p1", title_en="Marketing Diploma", title_ar="دبلوم التسويق")


class ProgramTests(Base):
    def test_create_and_read_defaults(self):
        p = Program.objects.get(slug="p1")
        self.assertEqual(p.kind, "diploma")
        self.assertEqual(p.status, "draft")
        self.assertEqual(p.access_mode, "paid")
        self.assertEqual(p.outcomes, [])
        self.assertEqual(p.completion_rules, {})
        self.assertIsNone(p.certificate_template)
        self.assertEqual(str(p), "Marketing Diploma")

    def test_no_price_field(self):
        names = {f.name for f in Program._meta.get_fields()}
        self.assertFalse({"price", "currency", "amount"} & names)

    def test_en_ar_titles(self):
        p = self.program
        self.assertEqual(p.title_for("ar"), "دبلوم التسويق")
        self.assertEqual(p.title_for("ar-EG"), "دبلوم التسويق")
        self.assertEqual(p.title_for("en"), "Marketing Diploma")
        self.assertEqual(p.title_for(None), "Marketing Diploma")
        self.assertEqual(p.title_for(""), "Marketing Diploma")

    def test_ar_falls_back_to_en_when_blank(self):
        p = Program.objects.create(slug="p2", title_en="English only")
        self.assertEqual(p.title_ar, "")
        self.assertEqual(p.title_for("ar"), "English only")

    def test_arabic_text_round_trips(self):
        p = Program.objects.create(slug="p3", title_en="T", description_ar="وصف طويل", outcomes=["نتيجة", "x"])
        p.refresh_from_db()
        self.assertEqual(p.description_ar, "وصف طويل")
        self.assertEqual(p.outcomes, ["نتيجة", "x"])

    def test_slug_unique(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Program.objects.create(slug="p1", title_en="Dup")

    def test_slug_case_differs_is_allowed(self):
        Program.objects.create(slug="P1", title_en="Upper")
        self.assertEqual(Program.objects.count(), 2)

    def test_title_en_required_by_validation(self):
        p = Program(slug="p9", title_en="")
        with self.assertRaises(ValidationError):
            p.full_clean()

    def test_bad_kind_rejected_by_validation(self):
        p = Program(slug="p9", title_en="T", kind="weekend")
        with self.assertRaises(ValidationError):
            p.full_clean()

    def test_training_kind(self):
        p = Program.objects.create(slug="t1", title_en="T", kind="training", access_mode="free")
        self.assertEqual(Program.objects.filter(kind="training", access_mode="free").count(), 1)
        self.assertEqual(p.status, "draft")


class ItemTests(Base):
    def _item(self, **kw):
        kw.setdefault("program", self.program)
        return ProgramItem.objects.create(**kw)

    def test_course_and_simulation_items(self):
        a = self._item(order=1, item_type="course", course=self.courses[0])
        b = self._item(order=2, item_type="simulation", simulation_template=self.sim, required=False)
        self.assertTrue(a.required)
        self.assertFalse(b.required)
        self.assertEqual(self.program.items.count(), 2)

    def test_ordering(self):
        self._item(order=3, item_type="course", course=self.courses[2])
        self._item(order=1, item_type="course", course=self.courses[0])
        self._item(order=2, item_type="course", course=self.courses[1])
        self.assertEqual([i.order for i in self.program.items.all()], [1, 2, 3])
        self.assertEqual(
            list(self.program.items.values_list("course__slug", flat=True)), ["c0", "c1", "c2"]
        )

    def test_order_zero_allowed(self):
        self._item(order=0, item_type="course", course=self.courses[0])
        self.assertEqual(self.program.items.first().order, 0)

    def test_order_unique_per_program(self):
        self._item(order=1, item_type="course", course=self.courses[0])
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._item(order=1, item_type="course", course=self.courses[1])

    def test_same_order_in_other_program_ok(self):
        other = Program.objects.create(slug="p2", title_en="Other")
        self._item(order=1, item_type="course", course=self.courses[0])
        self._item(program=other, order=1, item_type="course", course=self.courses[0])
        self.assertEqual(ProgramItem.objects.count(), 2)

    def test_negative_order_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._item(order=-1, item_type="course", course=self.courses[0])

    def test_no_reference_rejected_by_db(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._item(order=1, item_type="course")

    def test_two_references_rejected_by_db(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._item(order=1, item_type="course", course=self.courses[0], simulation_template=self.sim)

    def test_type_and_reference_mismatch_rejected_by_db(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._item(order=1, item_type="course", simulation_template=self.sim)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._item(order=2, item_type="simulation", course=self.courses[0])

    def test_unknown_type_rejected_by_db(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._item(order=1, item_type="session", course=self.courses[0])

    def test_clean_matches_db_rule(self):
        ok = ProgramItem(program=self.program, order=1, item_type="course", course=self.courses[0])
        ok.clean()
        for bad in (
            ProgramItem(program=self.program, order=1, item_type="course"),
            ProgramItem(program=self.program, order=1, item_type="simulation", course=self.courses[0]),
            ProgramItem(
                program=self.program, order=1, item_type="course",
                course=self.courses[0], simulation_template=self.sim,
            ),
            ProgramItem(program=self.program, order=1, item_type="session"),
        ):
            with self.assertRaises(ValidationError):
                bad.clean()

    def test_same_course_twice_with_different_order_allowed(self):
        self._item(order=1, item_type="course", course=self.courses[0])
        self._item(order=2, item_type="course", course=self.courses[0])
        self.assertEqual(self.program.items.count(), 2)

    def test_course_protected_from_delete(self):
        self._item(order=1, item_type="course", course=self.courses[0])
        with self.assertRaises(ProtectedError):
            self.courses[0].delete()

    def test_items_deleted_with_program(self):
        self._item(order=1, item_type="course", course=self.courses[0])
        self.program.delete()
        self.assertEqual(ProgramItem.objects.count(), 0)
        self.assertTrue(Course.objects.filter(pk=self.courses[0].pk).exists())

    def test_count_of_items_not_capped(self):
        for i in range(40):
            self._item(order=i, item_type="course", course=self.courses[i % 3])
        self.assertEqual(self.program.items.count(), 40)


class EnrollmentTests(Base):
    def test_create_defaults(self):
        e = ProgramEnrollment.objects.create(user=self.user, program=self.program)
        self.assertEqual(e.status, "active")
        self.assertEqual(e.progress_percentage, 0)
        self.assertIsNotNone(e.enrolled_at)
        self.assertIsNone(e.completed_at)
        self.assertEqual(self.user.program_enrollments.count(), 1)

    def test_one_enrollment_per_user_and_program(self):
        ProgramEnrollment.objects.create(user=self.user, program=self.program)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProgramEnrollment.objects.create(user=self.user, program=self.program)

    def test_other_user_or_program_allowed(self):
        other_prog = Program.objects.create(slug="p2", title_en="Other")
        ProgramEnrollment.objects.create(user=self.user, program=self.program)
        ProgramEnrollment.objects.create(user=self.other, program=self.program)
        ProgramEnrollment.objects.create(user=self.user, program=other_prog)
        self.assertEqual(ProgramEnrollment.objects.count(), 3)

    def test_progress_bounds(self):
        e = ProgramEnrollment.objects.create(user=self.user, program=self.program, progress_percentage=100)
        self.assertEqual(e.progress_percentage, 100)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProgramEnrollment.objects.create(user=self.other, program=self.program, progress_percentage=101)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProgramEnrollment.objects.create(user=self.other, program=self.program, progress_percentage=-1)

    def test_status_values_rejected_by_validation(self):
        e = ProgramEnrollment(user=self.user, program=self.program, status="gone")
        with self.assertRaises(ValidationError):
            e.full_clean()
        for s in ("active", "completed", "dropped"):
            ProgramEnrollment(user=self.user, program=self.program, status=s).full_clean(exclude=["user", "program"])

    def test_deleting_user_removes_enrollment(self):
        ProgramEnrollment.objects.create(user=self.other, program=self.program)
        self.other.delete()
        self.assertEqual(ProgramEnrollment.objects.count(), 0)


class AdminTests(Base):
    def test_models_registered_in_admin(self):
        for m in (Program, ProgramItem, ProgramEnrollment):
            if m is ProgramItem:
                continue  # inline only
            self.assertIn(m, django_admin.site._registry)

    def test_staff_can_open_admin_pages(self):
        staff = User.objects.create_user(email="s@t.com", password="Str0ng-Test-Pass!42", is_staff=True, is_superuser=True)
        self.client.force_login(staff)
        ProgramItem.objects.create(program=self.program, order=1, item_type="course", course=self.courses[0])
        ProgramEnrollment.objects.create(user=self.user, program=self.program)
        for url in (
            "/django-admin/programs/program/",
            f"/django-admin/programs/program/{self.program.pk}/change/",
            "/django-admin/programs/program/add/",
            "/django-admin/programs/programenrollment/",
        ):
            resp = self.client.get(url, follow=True)
            self.assertEqual(resp.status_code, 200, url)

    def test_learner_cannot_open_admin(self):
        self.client.force_login(self.user)
        resp = self.client.get("/django-admin/programs/program/")
        self.assertNotEqual(resp.status_code, 200)


class FlagTests(SimpleTestCase):
    def test_default_false(self):
        from django.conf import settings

        # base.py does not define the setting, so the shipped default is off.
        self.assertFalse(hasattr(settings, "PROGRAMS_ENABLED"))
        with patch.dict("os.environ", {"PROGRAMS_ENABLED": ""}):
            self.assertFalse(programs_enabled())

    def test_setting_true_and_false(self):
        with override_settings(PROGRAMS_ENABLED=True):
            self.assertTrue(programs_enabled())
        with override_settings(PROGRAMS_ENABLED=False):
            self.assertFalse(programs_enabled())

    def test_env_values(self):
        with override_settings(PROGRAMS_ENABLED=None):
            for raw, want in (("true", True), ("1", True), ("YES", True), ("false", False), ("0", False), ("", False), ("maybe", False)):
                with patch.dict("os.environ", {"PROGRAMS_ENABLED": raw}):
                    self.assertEqual(programs_enabled(), want, raw)


class MigrationTests(TestCase):
    def test_makemigrations_check_clean(self):
        out = StringIO()
        call_command("makemigrations", "--check", "--dry-run", stdout=out)
        self.assertIn("No changes", out.getvalue())
