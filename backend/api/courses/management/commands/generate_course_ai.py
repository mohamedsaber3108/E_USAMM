"""
Management command to generate courses using AI.

Usage:
    python manage.py generate_course_ai "Python Basics" "Learn Python programming"
    python manage.py generate_course_ai "Digital Marketing" "Master digital marketing strategies" --difficulty intermediate
"""
from django.core.management.base import BaseCommand
from services.ai_course_generator_service import get_ai_course_generator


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
        publish = options['publish']

        self.stdout.write(self.style.WARNING(f'\n🤖 AI Course Generator\n'))
        self.stdout.write(f'Title: {title}')
        self.stdout.write(f'Description: {description}')
        self.stdout.write(f'Difficulty: {difficulty}')
        self.stdout.write(f'Language: {language}\n')

        # Get generator service
        generator = get_ai_course_generator()

        # Step 1: Generate course data
        self.stdout.write(self.style.WARNING('Step 1: Generating course metadata...'))
        try:
            generated_data = generator.generate_course(
                title=title,
                description=description,
                instructor_email=instructor_email,
                difficulty=difficulty,
                language=language,
            )
            self.stdout.write(self.style.SUCCESS('✅ Course metadata generated'))

            # Show preview
            course_data = generated_data['course']
            cards_count = len(generated_data['cards'])
            self.stdout.write(f'  - Cards: {cards_count}')
            self.stdout.write(f'  - Learning Outcomes: {len(course_data.get("learning_outcomes", []))}')
            self.stdout.write(f'  - Duration: {course_data.get("duration_hours", 0)} hours')

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error generating course: {e}'))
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
                course.status = 'published'
                course.save()
                self.stdout.write(self.style.SUCCESS('✅ Course published'))
            else:
                self.stdout.write(self.style.WARNING('📝 Course saved as draft'))

            # Show access URL
            self.stdout.write(self.style.SUCCESS(f'\n🎉 Course generated successfully!'))
            self.stdout.write(f'View at: /admin/courses/course/{course.id}/change/')
            self.stdout.write(f'Public URL: /courses/{course.slug}/')

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error creating in database: {e}'))
            import traceback
            self.stdout.write(traceback.format_exc())
