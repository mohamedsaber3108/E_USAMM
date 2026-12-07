"""P14 T7: publish guard and validate_practice_templates command."""

from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from api.practice.models import ItemTemplate

GOOD = dict(
    family="numeric_calc", title="Multiply", title_ar="الضرب", stem="{a} times {b}", stem_ar="{a} في {b}",
    param_schema=[{"name": "a", "kind": "int", "min": 2, "max": 30}, {"name": "b", "kind": "int", "min": 2, "max": 30}],
    answer_spec={"expression": "a*b", "tolerance": {"abs": 0}, "unit": "EGP"},
)


def run(*args, **kw):
    out = StringIO()
    call_command("validate_practice_templates", *args, stdout=out, **kw)
    return out.getvalue()


class PublishGuardTests(TestCase):
    def make(self, code="g1", **kw):
        return ItemTemplate.objects.create(code=code, **{**GOOD, **kw})

    def test_publish_without_report_refused(self):
        tpl = self.make()
        tpl.status = "published"
        with self.assertRaises(ValidationError):
            tpl.save()
        self.assertEqual(ItemTemplate.objects.get(pk=tpl.pk).status, "draft")

    def test_create_as_published_without_report_refused(self):
        with self.assertRaises(ValidationError):
            self.make(status="published")
        self.assertEqual(ItemTemplate.objects.count(), 0)

    def test_full_clean_refuses_too(self):
        tpl = self.make()
        tpl.status = "published"
        with self.assertRaises(ValidationError):
            tpl.full_clean()

    def test_publish_after_passing_report(self):
        tpl = self.make()
        run("g1")
        tpl.refresh_from_db()
        self.assertTrue(tpl.validation_report["passed"])
        tpl.status = "published"
        tpl.save()
        self.assertEqual(ItemTemplate.objects.get(pk=tpl.pk).status, "published")

    def test_edit_after_validation_refused(self):
        tpl = self.make()
        run("g1")
        tpl.refresh_from_db()
        tpl.stem = "{a} multiplied by {b}"
        tpl.status = "published"
        with self.assertRaises(ValidationError):
            tpl.save()

    def test_failing_report_refused(self):
        tpl = self.make(stem_ar="", title_ar="")
        with self.assertRaises(CommandError):
            run("g1")
        tpl.refresh_from_db()
        self.assertFalse(tpl.validation_report["passed"])
        tpl.status = "published"
        with self.assertRaises(ValidationError):
            tpl.save()

    def test_published_row_can_still_be_saved(self):
        tpl = self.make()
        run("g1")
        tpl.refresh_from_db()
        tpl.status = "published"
        tpl.save()
        tpl.estimated_seconds = 90
        tpl.save()
        tpl.status = "retired"
        tpl.save()
        self.assertEqual(ItemTemplate.objects.get(pk=tpl.pk).status, "retired")


class ValidateCommandTests(TestCase):
    def test_pass_and_fail_lines_and_exit(self):
        ItemTemplate.objects.create(code="ok-1", **GOOD)
        ItemTemplate.objects.create(code="bad-1", **{**GOOD, "stem_ar": "", "title_ar": ""})
        out = StringIO()
        with self.assertRaises(CommandError):
            call_command("validate_practice_templates", stdout=out)
        text = out.getvalue()
        self.assertIn("PASS ok-1", text)
        self.assertIn("FAIL bad-1", text)
        self.assertTrue(ItemTemplate.objects.get(code="ok-1").validation_report["passed"])

    def test_no_save_stores_nothing(self):
        ItemTemplate.objects.create(code="ok-1", **GOOD)
        run("--no-save")
        self.assertEqual(ItemTemplate.objects.get(code="ok-1").validation_report, {})

    def test_unknown_code_is_an_error(self):
        with self.assertRaises(CommandError):
            run("nope")

    def test_retired_skipped_by_default(self):
        ItemTemplate.objects.create(code="old", status="retired", **{**GOOD, "stem_ar": ""})
        self.assertIn("0 checked", run())
