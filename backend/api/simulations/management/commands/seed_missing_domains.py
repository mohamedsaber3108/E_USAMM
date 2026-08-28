"""
Seed missing domain entries for all professions.
Creates Domain objects if they don't exist.
"""

from django.core.management.base import BaseCommand
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Seed missing domains for all professions'

    def handle(self, *args, **options):
        domains_created = 0

        domains_data = [
            {'name': 'Marketing', 'slug': 'marketing', 'description': 'Marketing strategy, campaigns, and growth', 'icon': '📢'},
            {'name': 'Business', 'slug': 'business', 'description': 'Business management, strategy, and operations', 'icon': '📊'},
            {'name': 'Product Management', 'slug': 'product-management', 'description': 'Product strategy, roadmaps, and delivery', 'icon': '📦'},
            {'name': 'Project Management', 'slug': 'project-management', 'description': 'Project planning, execution, and delivery', 'icon': '📋'},
            {'name': 'Entrepreneurship', 'slug': 'entrepreneurship', 'description': 'Startup building, fundraising, and growth', 'icon': '🚀'},
            {'name': 'Sales', 'slug': 'sales', 'description': 'Sales strategy, pipeline management, and closing', 'icon': '💰'},
            {'name': 'Human Resources', 'slug': 'human-resources', 'description': 'Talent management, culture, and employee relations', 'icon': '👥'},
            {'name': 'Finance', 'slug': 'finance', 'description': 'Financial planning, analysis, and management', 'icon': '💵'},
            {'name': 'Programming', 'slug': 'programming', 'description': 'Software development, coding, and engineering', 'icon': '💻'},
            {'name': 'Software Engineering', 'slug': 'software-engineering', 'description': 'System design, architecture, and development', 'icon': '⚙️'},
            {'name': 'UX/UI Design', 'slug': 'ux-ui-design', 'description': 'User experience, interface design, and usability', 'icon': '🎨'},
        ]

        for data in domains_data:
            domain, created = Domain.objects.get_or_create(
                slug=data['slug'],
                defaults={
                    'name': data['name'],
                    'description': data.get('description', ''),
                    'icon': data.get('icon', ''),
                }
            )

            if created:
                domains_created += 1
                self.stdout.write(self.style.SUCCESS(f'Created domain: {data["name"]}'))

        if domains_created == 0:
            self.stdout.write(self.style.WARNING('All domains already exist'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Successfully created {domains_created} domains'))
