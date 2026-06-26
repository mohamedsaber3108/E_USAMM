"""
Management command to generate test data for development and demos.

Creates:
- Sample users
- Sample categories
- Sample courses with cards
- Sample enrollments

Usage:
    python manage.py generate_test_data
    python manage.py generate_test_data --users 10
    python manage.py generate_test_data --courses 5
    python manage.py generate_test_data --reset
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify
from django.conf import settings
import random
import string
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Generate sample data for testing and demos."

    def add_arguments(self, parser):
        parser.add_argument(
            "--users",
            type=int,
            default=5,
            help="Number of test users to create (default: 5)",
        )
        parser.add_argument(
            "--courses",
            type=int,
            default=3,
            help="Number of test courses to create (default: 3)",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing test data before creating new",
        )
        parser.add_argument(
            "--enroll",
            action="store_true",
            help="Enroll test users in test courses",
        )

    def handle(self, *args, **options):
        num_users = options["users"]
        num_courses = options["courses"]
        reset = options["reset"]
        enroll = options["enroll"]

        self.stdout.write("Generating test data...")

        if reset:
            self._reset_test_data()

        # Create test instructor
        instructor = self._create_instructor()

        # Create categories
        categories = self._create_categories()

        # Create test users
        users = self._create_users(num_users)

        # Create courses
        courses = self._create_courses(num_courses, instructor, categories)

        # Enroll users
        if enroll:
            self._create_enrollments(users, courses)

        self.stdout.write(self.style.SUCCESS("\nTest data generation complete!"))
        self.stdout.write(f"  Users: {len(users)}")
        self.stdout.write(f"  Courses: {len(courses)}")
        self.stdout.write(f"  Categories: {len(categories)}")

    def _reset_test_data(self):
        """Delete existing test data."""
        self.stdout.write("Resetting test data...")

        from api.users.models import User
        from api.courses.models import Course, CourseCategory, CourseEnrollment, Card

        # Delete test users (those with test_ prefix)
        User.objects.filter(email__startswith="test_").delete()

        # Delete test courses
        Course.objects.filter(title__startswith="[TEST]").delete()

        self.stdout.write("  Test data reset complete")

    def _create_instructor(self):
        """Create or get test instructor."""
        from api.users.models import User

        instructor, created = User.objects.get_or_create(
            email="instructor@test.com",
            defaults={
                "first_name": "Test",
                "last_name": "Instructor",
                "is_staff": True,
            },
        )

        if created:
            instructor.set_password("testpass123")
            instructor.save()
            self.stdout.write(f"  Created instructor: {instructor.email}")
        else:
            self.stdout.write(f"  Using existing instructor: {instructor.email}")

        return instructor

    def _create_categories(self):
        """Create test categories."""
        from api.courses.models import CourseCategory

        categories_data = [
            {"name": "Freelancing", "description": "Freelancing skills and business"},
            {"name": "Technology", "description": "Tech and programming"},
            {"name": "Business", "description": "Business and entrepreneurship"},
        ]

        categories = []
        for cat_data in categories_data:
            cat, created = CourseCategory.objects.get_or_create(
                name=cat_data["name"],
                defaults={
                    "slug": slugify(cat_data["name"]),
                    "description": cat_data["description"],
                    "is_active": True,
                },
            )
            categories.append(cat)
            if created:
                self.stdout.write(f"  Created category: {cat.name}")

        return categories

    def _create_users(self, count):
        """Create test users."""
        from api.users.models import User

        users = []
        for i in range(1, count + 1):
            email = f"test_user{i}@test.com"
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "first_name": f"Test",
                    "last_name": f"User{i}",
                },
            )
            if created:
                user.set_password("testpass123")
                user.save()
                self.stdout.write(f"  Created user: {email}")
            users.append(user)

        return users

    def _create_courses(self, count, instructor, categories):
        """Create test courses with cards."""
        from api.courses.models import Course, Card

        courses = []

        course_templates = [
            {
                "title": "[TEST] Introduction to Freelancing",
                "subtitle": "Start your freelancing career",
                "description": "Learn the basics of freelancing and how to get started.",
                "difficulty": "beginner",
                "duration_hours": 5,
            },
            {
                "title": "[TEST] Advanced Web Development",
                "subtitle": "Master modern web technologies",
                "description": "Deep dive into advanced web development concepts.",
                "difficulty": "advanced",
                "duration_hours": 20,
            },
            {
                "title": "[TEST] Business Fundamentals",
                "subtitle": "Essential business skills",
                "description": "Learn core business concepts and strategies.",
                "difficulty": "intermediate",
                "duration_hours": 10,
            },
        ]

        for i in range(min(count, len(course_templates))):
            template = course_templates[i]
            category = categories[i % len(categories)]

            course, created = Course.objects.get_or_create(
                title=template["title"],
                defaults={
                    "slug": slugify(template["title"]),
                    "subtitle": template["subtitle"],
                    "description": template["description"],
                    "difficulty": template["difficulty"],
                    "duration_hours": template["duration_hours"],
                    "category": category,
                    "instructor": instructor,
                    "status": "published",
                    "pricing_type": "free",
                    "price": 0,
                    "is_featured": (i == 0),
                    "learning_outcomes": [
                        "Understand core concepts",
                        "Apply knowledge in practice",
                        "Build real-world projects",
                    ],
                },
            )

            if created:
                self._create_cards(course)
                self.stdout.write(f"  Created course: {course.title}")

            courses.append(course)

        return courses

    def _create_cards(self, course):
        """Create sample cards for a course."""
        from api.courses.models import Card

        card_types = ["knowledge", "quiz", "action", "discussion"]

        for i, card_type in enumerate(card_types * 3):  # 12 cards total
            card_num = i + 1
            Card.objects.create(
                course=course,
                card_id=f"{card_type[0]}{card_num}",
                card_type=card_type,
                title=f"{card_type.title()} Card {card_num}",
                content=f"This is the content for {card_type} card number {card_num}.",
                details=(
                    {
                        "explanation": "This is the explanation.",
                        "example": "Here is an example.",
                    }
                    if card_type == "knowledge"
                    else (
                        {
                            "options": ["Option A", "Option B", "Option C"],
                            "correctAnswer": 0,
                            "explanation": "Option A is correct.",
                        }
                        if card_type == "quiz"
                        else {}
                    )
                ),
                points=10,
                order=card_num,
                is_active=True,
                is_preview=(card_num <= 2),
            )
