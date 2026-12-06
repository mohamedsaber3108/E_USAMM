from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase, override_settings

from api.practice.flags import practice_v2_enabled, practice_v2_flag
from api.practice.models import ItemTemplate


class PracticeV2FlagParseTests(SimpleTestCase):
    """Mirror of sandbox StaffOnlyParseTests, with the safe state being OFF."""

    def test_off_values(self):
        for raw in (None, "", "ture", "True;", "TRUE;", "false", "0", "no", "off", " OFF ", "2", 1, True):
            self.assertFalse(practice_v2_flag(raw), repr(raw))

    def test_on_values(self):
        for raw in ("true", "True ", " TRUE", "1", "on", "yes", " On "):
            self.assertTrue(practice_v2_flag(raw), repr(raw))

    def test_helper_default_off(self):
        self.assertFalse(practice_v2_enabled())

    def test_helper_fails_closed(self):
        for value in (True,):
            with override_settings(PRACTICE_V2_ENABLED=value):
                self.assertTrue(practice_v2_enabled())
        for value in (False, None, "", "true", 1, "yes"):
            with override_settings(PRACTICE_V2_ENABLED=value):
                self.assertFalse(practice_v2_enabled(), repr(value))

    def test_helper_missing_setting(self):
        with override_settings():
            from django.conf import settings
            del settings.PRACTICE_V2_ENABLED
            self.assertFalse(practice_v2_enabled())


class ItemTemplateModelTests(TestCase):
    def test_status_choices(self):
        field = ItemTemplate._meta.get_field("status")
        self.assertEqual([c[0] for c in field.choices], ["draft", "review", "published", "retired"])
        self.assertEqual(field.default, "draft")

    def test_defaults(self):
        t = ItemTemplate.objects.create(code="roas-1", family="numeric_calc", title="ROAS", stem="Spend {s}")
        self.assertEqual(t.version, 1)
        self.assertEqual(t.status, "draft")
        self.assertEqual(t.param_schema, {})
        self.assertEqual(t.hints, [])
        self.assertEqual(t.source_citations, [])
        self.assertIsNone(t.course)

    def test_code_unique(self):
        ItemTemplate.objects.create(code="dup", family="mcq_param", title="A", stem="x")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ItemTemplate.objects.create(code="dup", family="numeric_calc", title="B", stem="y")

    def test_bilingual_fields_present(self):
        names = {f.name for f in ItemTemplate._meta.get_fields()}
        for n in ("title", "title_ar", "stem", "stem_ar", "worked_solution", "worked_solution_ar"):
            self.assertIn(n, names)
        t = ItemTemplate.objects.create(
            code="ar-1", family="numeric_calc", title="T", title_ar="ع", stem="S", stem_ar="س",
            worked_solution="W", worked_solution_ar="ح",
        )
        t.refresh_from_db()
        self.assertEqual((t.title_ar, t.stem_ar, t.worked_solution_ar), ("ع", "س", "ح"))
