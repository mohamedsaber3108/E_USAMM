"""
Import courses and bundles from Excel file.

Usage:
    python manage.py import_from_excel courses.xlsx
    python manage.py import_from_excel bundles.xlsx
"""
import openpyxl
from django.core.management.base import BaseCommand
from api.courses.models import Course, CourseBundle, CourseCategory

class Command(BaseCommand):
    help = 'Import courses or bundles from Excel file'

    def add_arguments(self, parser):
        parser.add_argument('file', type=str, help='Excel file path')

    def handle(self, *args, **options):
        file_path = options['file']
        wb = openpyxl.load_workbook(file_path)
        
        # Check if it's courses or bundles
        if 'Courses' in wb.sheetnames:
            self.import_courses(wb['Courses'])
        if 'Bundles' in wb.sheetnames:
            self.import_bundles(wb['Bundles'])

    def import_courses(self, sheet):
        for row in sheet.iter_rows(min_row=2, values_only=True):
            title, title_ar, desc, category, difficulty, duration = row[:6]
            Course.objects.create(
                title=title,
                title_ar=title_ar,
                description=desc,
                difficulty=difficulty,
                duration_hours=duration,
                status='draft'
            )
            self.stdout.write(f'Created: {title}')

    def import_bundles(self, sheet):
        for row in sheet.iter_rows(min_row=2, values_only=True):
            title, title_ar, desc, domain = row[:4]
            CourseBundle.objects.create(
                title=title,
                title_ar=title_ar,
                description=desc,
                domain=domain,
                is_official=True
            )
            self.stdout.write(f'Created bundle: {title}')
