import os
import sys
import django

sys.stdout.reconfigure(encoding='utf-8')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core import management

batches = [
    'seed_courses_batch2', 'seed_courses_batch3', 'seed_courses_batch4',
    'seed_courses_batch5', 'seed_courses_batch6', 'seed_courses_batch7',
    'seed_courses_batch8', 'seed_courses_batch9', 'seed_courses_batch10',
    'seed_courses_batch11', 'seed_courses_batch12', 'seed_courses_batch13',
    'seed_courses_batch14', 'seed_courses_batch15', 'seed_courses_batch16',
    'seed_courses_batch17', 'seed_new_courses', 'seed_course_2'
]

for batch in batches:
    try:
        print(f'\n=== Running {batch} ===')
        management.call_command(batch)
    except Exception as e:
        print(f'Error in {batch}: {e}')

print('\n\n=== FINAL COUNT ===')
from api.courses.models import Course, Card
print(f'Total Courses: {Course.objects.count()}')
print(f'Total Cards: {Card.objects.count()}')
