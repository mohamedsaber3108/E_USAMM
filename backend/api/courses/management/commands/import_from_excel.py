"""
Import courses and bundles from Excel file.
"""
import openpyxl
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from api.courses.models import Course, CourseBundle, CourseCategory

User = get_user_model()

class Command(BaseCommand):
    help = 'Import courses or bundles from Excel file'

    def add_arguments(self, parser):
        parser.add_argument('file', type=str, help='Excel file path')
        parser.add_argument('--instructor-email', type=str, default='admin@example.com', 
                          help='Instructor email (default: admin@example.com)')

    def handle(self, *args, **options):
        file_path = options['file']
        instructor_email = options['instructor_email']
        
        # Get or create instructor
        instructor = User.objects.filter(email=instructor_email).first()
        if not instructor:
            instructor = User.objects.filter(is_superuser=True).first()
        if not instructor:
            self.stdout.write(self.style.ERROR('No instructor found. Please specify --instructor-email'))
            return
            
        wb = openpyxl.load_workbook(file_path)
        
        if 'Courses' in wb.sheetnames:
            self.import_courses(wb['Courses'], instructor)
        if 'Bundles' in wb.sheetnames:
            self.import_bundles(wb['Bundles'])
            
        self.stdout.write(self.style.SUCCESS('Import completed!'))

    def import_courses(self, sheet, instructor):
        # Get default category
        category = CourseCategory.objects.first()
        
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row[0]:  # Skip empty rows
                continue
                
            title, title_ar, desc, cat_name, difficulty, duration = row[:6]
            
            course = Course.objects.create(
                slug=title.lower().replace(" ", "-")[:50],
                title=title,
                title_ar=title_ar or title,
                description=desc or '',
                description_ar=desc or '',
                difficulty=difficulty or 'beginner',
                duration_hours=duration or 10,
                instructor=instructor,
                category=category,
                status='draft'
            )
            self.stdout.write(f'✅ Created: {title}')

    def import_bundles(self, sheet):
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row[0]:
                continue
                
            title, title_ar, desc, domain = row[:4]
            bundle = CourseBundle.objects.create(
                title=title,
                title_ar=title_ar or title,
                description=desc or '',
                description_ar=desc or '',
                domain=domain or 'general',
                is_official=True,
                is_active=True
            )
            self.stdout.write(f'✅ Created bundle: {title}')
