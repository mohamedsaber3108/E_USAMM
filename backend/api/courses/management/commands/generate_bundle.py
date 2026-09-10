"""
Management command to generate bundles using AI
Usage: python manage.py generate_bundle "Full Stack Developer Path"
       python manage.py generate_bundle "AI & Machine Learning Career Track" --courses "Machine Learning,Deep Learning,Python"
"""
from django.core.management.base import BaseCommand
from services.course_generator import create_bundle_from_topic


class Command(BaseCommand):
    help = "Generate a course bundle using AI"

    def add_arguments(self, parser):
        parser.add_argument("topic", type=str, help="Bundle topic to generate")
        parser.add_argument(
            "--courses",
            type=str,
            default=None,
            help="Comma-separated list of course titles to include (optional)"
        )

    def handle(self, *args, **options):
        topic = options["topic"]
        courses_arg = options["courses"]

        course_titles = None
        if courses_arg:
            course_titles = [c.strip() for c in courses_arg.split(",")]

        self.stdout.write(f"Generating bundle: {topic}")
        if course_titles:
            self.stdout.write(f"Using courses: {', '.join(course_titles)}")

        self.stdout.write(self.style.WARNING("\nThis will take 15-30 seconds...\n"))

        bundle = create_bundle_from_topic(topic, course_titles)

        if bundle:
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n✅ Created: {bundle.title}\n"
                    f"   Domain: {bundle.domain}\n"
                    f"   Courses: {bundle.courses.count()}\n"
                    f"   Hours: {bundle.estimated_hours}\n"
                    f"   Outcomes: {len(bundle.learning_outcomes)}\n"
                )
            )
            self.stdout.write("\n📚 Included courses:")
            for course in bundle.courses.all():
                self.stdout.write(f"   - {course.title}")
        else:
            self.stderr.write(self.style.ERROR("❌ Failed to generate bundle"))
