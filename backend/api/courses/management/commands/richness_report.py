"""Print card richness scores per course (P23 A4). Read-only: it writes nothing.

Usage:
  manage.py richness_report                 # every course with active cards
  manage.py richness_report --course-id 12  # one course
  manage.py richness_report --cards         # also one line per card
"""

from django.core.management.base import BaseCommand, CommandError

from api.courses.models import Course
from services import card_richness as rich


class Command(BaseCommand):
    help = "Print card richness scores per course. Read-only."

    def add_arguments(self, parser):
        parser.add_argument("--course-id", type=int, default=None)
        parser.add_argument("--cards", action="store_true", help="also print every card score")

    def handle(self, *args, **options):
        courses = Course.objects.order_by("id")
        if options["course_id"] is not None:
            courses = courses.filter(pk=options["course_id"])
            if not courses.exists():
                raise CommandError(f"no course with id {options['course_id']}")
        out = self.stdout.write
        out(f"Richness: card minimum {rich.CARD_THRESHOLD}, lesson average minimum {rich.LESSON_THRESHOLD}, "
            f"blocking={'on' if rich.blocking_enabled() else 'off'}")
        shown = 0
        for course in courses:
            result = rich.score_course(course)
            if not result["cards_total"]:
                continue
            shown += 1
            out(f"course {course.pk} {course.slug}: avg {result['average']}, cards {result['cards_total']}, "
                f"below {result['cards_below']}, lessons below {result['lessons_below']}")
            if options["cards"]:
                for lesson in result["lessons"]:
                    for s in lesson["cards"]:
                        flag = "ok" if s["passes"] else "LOW"
                        out(f"  lesson {lesson['lesson_id']} card {s['card_id']}: {s['score']} {flag}")
        out(f"{shown} course(s) scored")
