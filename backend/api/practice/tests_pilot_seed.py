"""P14 T11: seed_practice_pilot."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, Domain
from api.practice.models import ItemTemplate
from api.practice.pilot_templates import PILOT_TEMPLATES
from services.practice_validator import validate_template


def seed():
    out = StringIO()
    call_command("seed_practice_pilot", stdout=out)
    return out.getvalue()


def snapshot():
    return list(ItemTemplate.objects.order_by("code").values())


class PilotSeedTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = get_user_model().objects.create_user(email="t@t.com", password="Str0ng-Test-Pass!42")
        for slug in ("javascript-essentials", "digital-marketing-mastery"):
            Course.objects.create(
                title=slug, slug=slug, description="d", category=cat, difficulty="beginner",
                duration_hours=1, instructor=teacher, status="published",
            )

    def test_twelve_templates_six_per_family(self):
        seed()
        rows = ItemTemplate.objects.all()
        self.assertEqual(rows.count(), 12)
        self.assertEqual(rows.filter(family="mcq_param").count(), 6)
        self.assertEqual(rows.filter(family="numeric_calc").count(), 6)
        self.assertEqual(rows.filter(course__slug="javascript-essentials").count(), 6)
        self.assertEqual(rows.filter(course__slug="digital-marketing-mastery").count(), 6)

    def test_running_twice_gives_same_rows(self):
        seed()
        first = snapshot()
        out = seed()
        self.assertEqual(snapshot(), first)
        self.assertIn("0 created, 0 updated, 12 unchanged", out)

    def test_every_template_passes_the_validator(self):
        seed()
        for tpl in ItemTemplate.objects.all():
            report = validate_template(tpl)
            self.assertTrue(report["passed"], "%s: %s" % (tpl.code, report["failures"]))

    def test_none_is_published_and_content_has_both_languages(self):
        seed()
        self.assertFalse(ItemTemplate.objects.exclude(status="draft").exists())
        for tpl in ItemTemplate.objects.all():
            self.assertTrue(tpl.title_ar and tpl.stem_ar and tpl.worked_solution_ar, tpl.code)

    def test_edited_draft_is_restored_and_published_row_is_kept(self):
        seed()
        ItemTemplate.objects.filter(code="pilot-js-num-remainder").update(title="changed")
        ItemTemplate.objects.filter(code="pilot-js-num-loop-sum").update(status="published", title="owner edit")
        out = seed()
        self.assertEqual(ItemTemplate.objects.get(code="pilot-js-num-remainder").title, "The remainder operator")
        kept = ItemTemplate.objects.get(code="pilot-js-num-loop-sum")
        self.assertEqual((kept.status, kept.title), ("published", "owner edit"))
        self.assertIn("KEEP pilot-js-num-loop-sum", out)

    def test_missing_course_is_skipped_with_warning(self):
        Course.objects.filter(slug="digital-marketing-mastery").delete()
        out = seed()
        self.assertEqual(ItemTemplate.objects.count(), 6)
        self.assertIn("SKIP pilot-mk-num-roas", out)

    @override_settings(PRACTICE_V2_ENABLED=True)
    def test_owner_flow_seed_validate_publish_then_learner_can_drill(self):
        seed()
        call_command("validate_practice_templates", stdout=StringIO())
        for tpl in ItemTemplate.objects.all():
            tpl.status = "published"
            tpl.save()
        learner = get_user_model().objects.create_user(email="l@t.com", password="Str0ng-Test-Pass!42")
        client = APIClient()
        client.force_authenticate(learner)
        listed = client.get("/api/v1/practice/v2/templates/").json()
        self.assertEqual(len(listed), 12)
        for row in listed:
            r = client.post("/api/v1/practice/v2/next/", {"template": row["code"]}, format="json")
            self.assertEqual(r.status_code, 201, row["code"])
            self.assertNotIn("answer_key", r.content.decode())

    def test_codes_are_unique(self):
        codes = [t["code"] for t in PILOT_TEMPLATES]
        self.assertEqual(len(codes), len(set(codes)))
