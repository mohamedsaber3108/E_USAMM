# Generated data migration for default certificate template

from django.db import migrations


def create_default_certificate_template(apps, schema_editor):
    """Create default certificate template"""
    CertificateTemplate = apps.get_model('courses', 'CertificateTemplate')
    
    # Check if a default template already exists
    if CertificateTemplate.objects.filter(is_default=True).exists():
        return
    
    # Create default template
    CertificateTemplate.objects.create(
        name="Default E-USAM Certificate",
        description="Default certificate template for all courses. Features a professional landscape design with verification QR code.",
        is_default=True,
        is_active=True,
        orientation='landscape',
        primary_color='#1E40AF',  # Blue
        secondary_color='#059669',  # Green
        text_color='#1F2937',  # Dark gray
        title_text='Certificate of Completion',
        congratulations_message='Congratulations! You have successfully completed',
        footer_text='This certificate verifies that the above-named individual has successfully completed the course requirements on E-USAM Platform.',
        signature_name='E-USAM Platform',
        signature_title='Chief Learning Officer',
        show_trophy=True,
        show_badge=True,
        show_qr_code=True,
        title_font_size=48,
        name_font_size=36,
        body_font_size=18,
    )


def reverse_default_certificate_template(apps, schema_editor):
    """Remove default certificate template"""
    CertificateTemplate = apps.get_model('courses', 'CertificateTemplate')
    CertificateTemplate.objects.filter(name="Default E-USAM Certificate").delete()


class Migration(migrations.Migration):

    dependencies = [
        ('courses', '0002_certificatetemplate_certificate'),
    ]

    operations = [
        migrations.RunPython(
            create_default_certificate_template,
            reverse_default_certificate_template
        ),
    ]