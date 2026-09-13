"""
Management command to generate courses using AI
Usage: python manage.py generate_course "Cybersecurity Fundamentals"
       python manage.py generate_course "React Advanced Patterns" --requirements "Focus on hooks, performance, TypeScript"
       python manage.py generate_course "Digital Marketing" --category digital-marketing
"""
from django.core.management.base import BaseCommand
from services.course_generator import create_course_from_topic


class Command(BaseCommand):
    help = "Generate a comprehensive course using AI"

    def add_arguments(self, parser):
        parser.add_argument("topic", type=str, help="Course topic to generate")
        parser.add_argument(
            "--requirements",
            type=str,
            default="",
            help="Additional requirements or focus areas"
        )
        parser.add_argument(
            "--category",
            type=str,
            default=None,
            help="Specific category slug (web-development, data-science, etc.)"
        )

    def handle(self, *args, **options):
        topic = options["topic"]
        requirements = options["requirements"]
        category = options["category"]

        self.stdout.write(f"Generating course: {topic}")
        if requirements:
            self.stdout.write(f"Requirements: {requirements}")
        if category:
            self.stdout.write(f"Category: {category}")

        self.stdout.write(self.style.WARNING("\nThis will take 30-60 seconds...\n"))

        course = create_course_from_topic(topic, requirements, category)

        if course:
            self.stdout.write(
                self.style.SUCCESS(
                    f"\n✅ Created: {course.title}\n"
                    f"   Slug: {course.slug}\n"
                    f"   Cards: {course.total_cards}\n"
                    f"   Points: {course.total_points}\n"
                    f"   Category: {course.category.name if course.category else 'None'}\n"
                )
            )
        else:
            self.stderr.write(self.style.ERROR("❌ Failed to generate course"))
