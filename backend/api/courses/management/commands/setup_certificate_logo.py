"""
Management command to set up USAM logo in certificate template.
"""
from django.core.management.base import BaseCommand
from django.core.files import File
from django.core.files.base import ContentFile
from api.courses.models import CertificateTemplate
import os


class Command(BaseCommand):
    help = 'Set up USAM logo in certificate template'

    def handle(self, *args, **options):
        # Get default template
        template = CertificateTemplate.objects.filter(is_default=True).first()

        if not template:
            self.stdout.write(self.style.WARNING('No default certificate template found. Creating one...'))
            template = CertificateTemplate.objects.create(
                name='Default USAM Certificate',
                name_ar='شهادة يو سام الافتراضية',
                orientation='landscape',
                primary_color='#1E40AF',  # Blue
                secondary_color='#10B981',  # Green
                font_title='Arial',
                font_body='Arial',
                is_default=True,
            )
            self.stdout.write(self.style.SUCCESS(f'Created default template: {template.name}'))

        # Path to logo
        logo_path = os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..', 'frontend', 'public', 'logo.svg')
        logo_path = os.path.normpath(logo_path)

        if not os.path.exists(logo_path):
            self.stdout.write(self.style.ERROR(f'Logo file not found at: {logo_path}'))
            self.stdout.write(self.style.WARNING('Please ensure frontend/public/logo.svg exists'))
            return

        # Read logo file
        with open(logo_path, 'rb') as f:
            logo_content = f.read()

        # Save logo to template
        template.logo_image.save('usam_logo.svg', ContentFile(logo_content), save=False)

        # Add signature placeholder if not exists
        if not template.signature_image:
            # Create a simple placeholder text file (will be replaced later)
            signature_placeholder = b'USAM Platform - Signature Placeholder'
            template.signature_image.save('signature_placeholder.txt', ContentFile(signature_placeholder), save=False)

        template.save()

        self.stdout.write(self.style.SUCCESS(f'✅ Successfully updated certificate template!'))
        self.stdout.write(self.style.SUCCESS(f'   - Logo: {template.logo_image.name}'))
        self.stdout.write(self.style.SUCCESS(f'   - Template ID: {template.id}'))
        self.stdout.write(self.style.SUCCESS(f'   - Orientation: {template.orientation}'))
        self.stdout.write(self.style.SUCCESS(f'   - Primary Color: {template.primary_color}'))
