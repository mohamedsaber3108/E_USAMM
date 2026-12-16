"""E1 / P21-A1-T4: ProgramDeckSettings (model, API permission, audit log, migration is additive)."""
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.access.models import Grant
from api.core.models import AdminAuditLog
from api.decks.models import ProgramDeckSettings
from api.programs.models import Program
from api.users.models import User

PW = "Str0ng-Test-Pass!42"
CODE = "programs.program.configure"


def url(pk):
    return f"/api/v1/decks/admin/programs/{pk}/deck-settings/"


@override_settings(DECKS_ENABLED=True)
class Base(TestCase):
    def setUp(self):
        self.program = Program.objects.create(slug="p", title_en="P")
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.allowed = User.objects.create_user(email="a@t.com", password=PW, is_staff=True)
        Grant.objects.create(user=self.allowed, code=CODE)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.api = APIClient()

    def as_user(self, user):
        self.api.force_authenticate(User.objects.get(pk=user.pk))


class ModelTests(Base):
    def test_defaults_and_one_row_per_program(self):
        row = ProgramDeckSettings.objects.create(program=self.program)
        self.assertEqual((row.lectures_count, row.lecture_minutes, row.cards_per_lecture), (12, 60, 25))
        self.assertEqual((row.density, row.interaction_level), ("standard", "medium"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProgramDeckSettings.objects.create(program=self.program)

    def test_row_goes_with_its_program_only(self):
        ProgramDeckSettings.objects.create(program=self.program)
        other = Program.objects.create(slug="q", title_en="Q")
        self.assertFalse(ProgramDeckSettings.objects.filter(program=other).exists())


class PermissionTests(Base):
    def test_anonymous_401(self):
        self.assertEqual(self.api.get(url(self.program.pk)).status_code, 401)
        self.assertEqual(self.api.put(url(self.program.pk), {}, format="json").status_code, 401)

    def test_learner_403(self):
        self.as_user(self.learner)
        self.assertEqual(self.api.get(url(self.program.pk)).status_code, 403)

    def test_staff_without_code_403(self):
        self.as_user(self.staff)
        self.assertEqual(self.api.get(url(self.program.pk)).status_code, 403)
        self.assertEqual(self.api.put(url(self.program.pk), {"lectures_count": 3}, format="json").status_code, 403)
        self.assertFalse(ProgramDeckSettings.objects.exists())

    def test_staff_with_code_200(self):
        self.as_user(self.allowed)
        r = self.api.get(url(self.program.pk))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["lectures_count"], 12)
        self.assertFalse(ProgramDeckSettings.objects.exists(), "GET must not create a row")

    @override_settings(DECKS_ENABLED=False)
    def test_flag_off_404_after_permission(self):
        self.as_user(self.allowed)
        self.assertEqual(self.api.get(url(self.program.pk)).status_code, 404)
        self.as_user(self.staff)
        self.assertEqual(self.api.get(url(self.program.pk)).status_code, 403)

    def test_unknown_program_404(self):
        self.as_user(self.allowed)
        self.assertEqual(self.api.get(url(999999)).status_code, 404)


class WriteTests(Base):
    def test_put_saves_and_writes_audit_row(self):
        self.as_user(self.allowed)
        body = {"lectures_count": 8, "lecture_minutes": 90, "density": "dense", "languages": ["ar", "en", "ar"]}
        r = self.api.put(url(self.program.pk), body, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        row = ProgramDeckSettings.objects.get(program=self.program)
        self.assertEqual((row.lectures_count, row.lecture_minutes, row.density), (8, 90, "dense"))
        self.assertEqual(row.languages, ["ar", "en"])
        self.assertEqual(row.updated_by_id, self.allowed.pk)
        log = AdminAuditLog.objects.get(action="program_deck_settings.update")
        self.assertEqual((log.model_name, log.object_id, log.user_id), ("ProgramDeckSettings", str(self.program.pk), self.allowed.pk))

    def test_bad_values_refused_and_not_logged(self):
        self.as_user(self.allowed)
        for bad in ({"lectures_count": 0}, {"lecture_minutes": 4}, {"cards_per_lecture": 500},
                    {"density": "huge"}, {"languages": ["fr"]}, {"languages": []}):
            r = self.api.put(url(self.program.pk), bad, format="json")
            self.assertEqual(r.status_code, 400, (bad, r.content))
        self.assertFalse(AdminAuditLog.objects.filter(action="program_deck_settings.update").exists())


class MigrationTests(TestCase):
    def test_0005_only_creates_the_new_table(self):
        from api.decks.migrations import __name__ as _pkg  # noqa: F401
        import importlib

        mig = importlib.import_module("api.decks.migrations.0005_program_deck_settings").Migration
        self.assertEqual([type(op).__name__ for op in mig.operations], ["CreateModel"])
        self.assertEqual(mig.operations[0].name, "ProgramDeckSettings")
