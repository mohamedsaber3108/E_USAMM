from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from api.careers.models import CareerGoal, RoadmapMilestone
from api.courses.models import Course, CourseCategory


def run(*args):
    out = StringIO()
    call_command("seed_career_goals", *args, stdout=out)
    return out.getvalue()


class SeedCareerGoalsTests(TestCase):
    def setUp(self):
        cat = CourseCategory.objects.create(name="Tech", slug="tech")
        self.course = Course.objects.create(
            title="Python for Data Analysis",
            slug="python-for-data-analysis",
            description="x",
            category=cat,
            duration_hours=1,
            instructor=get_user_model().objects.create_user(
                email="i@example.com", password="x"
            ),
        )

    def test_creates_goals_with_both_languages(self):
        run()
        self.assertEqual(CareerGoal.objects.count(), 8)
        for goal in CareerGoal.objects.all():
            self.assertTrue(goal.title and goal.title_ar)
            self.assertTrue(goal.description and goal.description_ar)

    def test_all_created_goals_are_unpublished(self):
        run()
        self.assertFalse(CareerGoal.objects.filter(active=True).exists())

    def test_idempotent_and_existing_goal_left_alone(self):
        CareerGoal.objects.create(
            slug="data-analyst", title="Mine", description="keep", active=True
        )
        run()
        before = list(CareerGoal.objects.values_list("id", "slug", "title", "active"))
        milestones = RoadmapMilestone.objects.count()
        out = run()
        self.assertEqual(
            before, list(CareerGoal.objects.values_list("id", "slug", "title", "active"))
        )
        self.assertEqual(milestones, RoadmapMilestone.objects.count())
        mine = CareerGoal.objects.get(slug="data-analyst")
        self.assertEqual((mine.title, mine.active), ("Mine", True))
        self.assertIn("exists, left alone: data-analyst", out)

    def test_missing_course_is_skipped_and_printed(self):
        out = run()
        self.assertIn("missing course, link skipped: python-for-absolute-beginners", out)
        linked = RoadmapMilestone.objects.filter(course__isnull=False)
        self.assertTrue(linked.exists())
        self.assertEqual({m.course_id for m in linked}, {self.course.id})

    def test_dry_run_changes_nothing(self):
        out = run("--dry-run")
        self.assertEqual(CareerGoal.objects.count(), 0)
        self.assertIn("would create (inactive): data-analyst", out)
