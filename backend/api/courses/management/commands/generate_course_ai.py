"""
Management command to generate courses using Enhanced AI Generator.

Usage:
    python manage.py generate_course_ai "Python Basics" "Learn Python programming"
    python manage.py generate_course_ai "Digital Marketing" "Master digital marketing strategies" --difficulty intermediate --cards 35
"""
from django.core.management.base import BaseCommand
from services.enhanced_course_generator import get_enhanced_generator


class Command(BaseCommand):
    help = 'Generate a complete course using AI from title and description'

    def add_arguments(self, parser):
        parser.add_argument('title', type=str, help='Course title')
        parser.add_argument('description', type=str, help='Course description')
        parser.add_argument(
            '--instructor-email',
            type=str,
            default='admin@usamif.com',
            help='Instructor email address'
        )
        parser.add_argument(
            '--difficulty',
            type=str,
            choices=['beginner', 'intermediate', 'advanced'],
            default='beginner',
            help='Course difficulty level'
        )
        parser.add_argument(
            '--language',
            type=str,
            choices=['en', 'ar'],
            default='en',
            help='Primary course language'
        )
        parser.add_argument(
            '--cards',
            type=int,
            default=30,
            help='Number of cards to generate (minimum 30)'
        )
        parser.add_argument(
            '--publish',
            action='store_true',
            help='Publish course immediately (default: draft)'
        )

    def handle(self, *args, **options):
        title = options['title']
        description = options['description']
        instructor_email = options['instructor_email']
        difficulty = options['difficulty']
        language = options['language']
        target_cards = options['cards']
        publish = options['publish']

        self.stdout.write(self.style.WARNING(f'\n🎯 Enhanced AI Course Generator\n'))
        self.stdout.write(f'Title: {title}')
        self.stdout.write(f'Description: {description}')
        self.stdout.write(f'Difficulty: {difficulty}')
        self.stdout.write(f'Language: {language}')
        self.stdout.write(f'Target Cards: {target_cards}\n')

        # Get enhanced generator service
        generator = get_enhanced_generator()

        # Step 1: Generate course data
        self.stdout.write(self.style.WARNING('Step 1: Generating course with AI...'))
        try:
            generated_data = generator.generate_course(
                title=title,
                description=description,
                instructor_email=instructor_email,
                difficulty=difficulty,
                language=language,
                target_card_count=target_cards,
            )
            self.stdout.write(self.style.SUCCESS('✅ Course generated'))

            # Show preview
            course_data = generated_data['course']
            cards_count = len(generated_data['cards'])
            self.stdout.write(f'  - Cards: {cards_count}')
            self.stdout.write(f'  - Learning Outcomes: {len(course_data.get("learning_outcomes", []))}')
            self.stdout.write(f'  - Duration: {course_data.get("duration_hours", 0)} hours')
            self.stdout.write(f'  - Category: {generated_data.get("category").name if generated_data.get("category") else "General"}')

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error generating course: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
            return

        # Step 2: Create in database
        self.stdout.write(self.style.WARNING('\nStep 2: Creating course in database...'))
        try:
            course = generator.create_course_in_database(generated_data)

            if not course:
                self.stdout.write(self.style.ERROR('❌ Failed to create course in database'))
                return

            self.stdout.write(self.style.SUCCESS(f'✅ Course created: {course.title}'))
            self.stdout.write(f'  - Course ID: {course.id}')
            self.stdout.write(f'  - Slug: {course.slug}')
            self.stdout.write(f'  - Total Cards: {course.total_cards}')
            self.stdout.write(f'  - Total Points: {course.total_points}')

            # Publish if requested
            if publish:
                from services.quality_assurance_service import PublishBlocked, ensure_publishable
                try:
                    ensure_publishable(course)
                except PublishBlocked as blocked:
                    self.stdout.write(self.style.WARNING(
                        f"⚠️  Not published: {len(blocked.blocking_issues)} "
                        f"quality-gate blocking issue(s): {blocked.blocking_issues}. Course stays draft."
                    ))
                else:
                    course.status = 'published'
                    course.published_at = course.updated_at
                    course.save()
                    self.stdout.write(self.style.SUCCESS('✅ Course published'))
            else:
                self.stdout.write(self.style.WARNING('📝 Course saved as draft'))

            # Show access URL
            self.stdout.write(self.style.SUCCESS(f'\n🎉 Course generated successfully!'))
            self.stdout.write(f'Admin: https://edu.usamif.com/admin/courses/course/{course.id}/change/')
            self.stdout.write(f'Public: https://edu.usamif.com/courses/{course.slug}/')

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error creating in database: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
