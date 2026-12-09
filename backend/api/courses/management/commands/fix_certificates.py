"""
Fix certificate generation pipeline.

Ensures:
1. All published courses have has_certificates=True
2. A default certificate template exists
3. Any completed enrollments that are missing certificates get them generated

Usage:
    python manage.py fix_certificates          # Audit only
    python manage.py fix_certificates --fix    # Apply fixes
"""
import logging
from django.core.management.base import BaseCommand
from django.utils import timezone

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Audit and fix certificate generation pipeline'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fix',
            action='store_true',
            help='Apply fixes (default: audit only)'
        )

    def handle(self, *args, **options):
        from api.courses.models import (
            Course, CourseEnrollment, Certificate, CertificateTemplate
        )
        from services.certificate_service import get_certificate_service
        from api.billing.errors import EntitlementDenied

        fix_mode = options['fix']

        self.stdout.write(self.style.WARNING('\n=== Certificate Pipeline Audit ===\n'))

        # 1. Check for default template
        self.stdout.write('1. Certificate Template:')
        template = CertificateTemplate.get_default()
        if template:
            self.stdout.write(self.style.SUCCESS(f'   Default template exists: "{template.name}"'))
        else:
            self.stdout.write(self.style.ERROR('   NO default certificate template!'))
            if fix_mode:
                template = CertificateTemplate.objects.create(
                    name="E-USAM Professional Certificate",
                    is_default=True,
                    orientation="landscape",
                    primary_color="#1e3a5f",
                    secondary_color="#059669",
                    text_color="#1f2937",
                    title_text="Certificate of Completion",
                    congratulations_message="This is to certify that",
                    footer_text="This certificate verifies the successful completion of the course on the E-USAM learning platform.",
                    signature_name="E-USAM Platform",
                    signature_title="Learning Director",
                    title_font_size=36,
                    name_font_size=32,
                    body_font_size=16,
                    show_trophy=True,
                    show_badge=True,
                    show_qr_code=True,
                )
                self.stdout.write(self.style.SUCCESS('   Created default template'))

        # 2. Check courses with has_certificates=False
        self.stdout.write('\n2. Course Certificate Settings:')
        published_courses = Course.objects.filter(status='published')
        total_published = published_courses.count()
        without_certs = published_courses.filter(has_certificates=False).count()
        with_certs = published_courses.filter(has_certificates=True).count()

        self.stdout.write(f'   Published courses: {total_published}')
        self.stdout.write(f'   With certificates enabled: {with_certs}')
        if without_certs > 0:
            self.stdout.write(self.style.ERROR(f'   Without certificates: {without_certs}'))
            if fix_mode:
                updated = published_courses.filter(has_certificates=False).update(has_certificates=True)
                self.stdout.write(self.style.SUCCESS(f'   Enabled certificates on {updated} courses'))
        else:
            self.stdout.write(self.style.SUCCESS('   All published courses have certificates enabled'))

        # 3. Check for completed enrollments missing certificates
        self.stdout.write('\n3. Missing Certificates:')
        completed_enrollments = CourseEnrollment.objects.filter(
            status='completed'
        ).select_related('user', 'course')

        total_completed = completed_enrollments.count()
        self.stdout.write(f'   Total completed enrollments: {total_completed}')

        missing_certs = []
        for enrollment in completed_enrollments:
            has_cert = Certificate.objects.filter(
                user=enrollment.user,
                course=enrollment.course,
                is_revoked=False
            ).exists()
            if not has_cert:
                missing_certs.append(enrollment)

        if missing_certs:
            self.stdout.write(self.style.ERROR(f'   Missing certificates: {len(missing_certs)}'))
            if fix_mode and template:
                generated = 0
                failed = 0
                pending = 0
                cert_service = get_certificate_service()

                for enrollment in missing_certs:
                    try:
                        cert = cert_service.generate_certificate(
                            user=enrollment.user,
                            course=enrollment.course,
                            enrollment=enrollment
                        )
                        if cert:
                            generated += 1
                        else:
                            failed += 1
                    except EntitlementDenied:
                        # The service already recorded it as a PendingCertificate; it is issued when the plan allows.
                        pending += 1
                    except Exception as e:
                        failed += 1
                        logger.error(f"Failed to generate certificate: {e}")

                self.stdout.write(self.style.SUCCESS(f'   Generated: {generated} certificates'))
                if pending:
                    self.stdout.write(self.style.WARNING(f'   Waiting for the learner plan: {pending}'))
                if failed:
                    self.stdout.write(self.style.ERROR(f'   Failed: {failed}'))
        else:
            self.stdout.write(self.style.SUCCESS('   All completed enrollments have certificates'))

        # 4. Check for certificates without PDF files
        self.stdout.write('\n4. Certificate PDF Files:')
        all_certs = Certificate.objects.filter(is_revoked=False)
        total_certs = all_certs.count()
        missing_pdf = all_certs.filter(pdf_file='').count()

        self.stdout.write(f'   Total certificates: {total_certs}')
        if missing_pdf > 0:
            self.stdout.write(self.style.ERROR(f'   Missing PDF: {missing_pdf}'))
            if fix_mode and template:
                cert_service = get_certificate_service()
                regenerated = 0
                for cert in all_certs.filter(pdf_file='').select_related('user', 'course'):
                    try:
                        from django.core.files.base import ContentFile
                        cert.template = template
                        pdf_content = cert_service._generate_pdf(cert, template)
                        filename = f"certificate_{cert.certificate_id}.pdf"
                        cert.pdf_file.save(filename, ContentFile(pdf_content), save=True)
                        regenerated += 1
                    except Exception as e:
                        logger.error(f"Failed to regenerate PDF for {cert.certificate_id}: {e}")

                self.stdout.write(self.style.SUCCESS(f'   Regenerated: {regenerated} PDFs'))
        else:
            self.stdout.write(self.style.SUCCESS('   All certificates have PDF files'))

        # 5. Check is_public flag for verification
        self.stdout.write('\n5. Certificate Visibility:')
        private_certs = all_certs.filter(is_public=False).count()
        if private_certs > 0:
            self.stdout.write(self.style.WARNING(f'   Private (not verifiable): {private_certs}'))
            if fix_mode:
                updated = all_certs.filter(is_public=False).update(is_public=True)
                self.stdout.write(self.style.SUCCESS(f'   Made {updated} certificates public'))
        else:
            self.stdout.write(self.style.SUCCESS('   All certificates are publicly verifiable'))

        # Summary
        self.stdout.write(self.style.WARNING('\n=== Summary ==='))
        issues = []
        if not template and not fix_mode:
            issues.append('No default certificate template')
        if without_certs > 0 and not fix_mode:
            issues.append(f'{without_certs} courses without certificates enabled')
        if missing_certs and not fix_mode:
            issues.append(f'{len(missing_certs)} completed enrollments without certificates')
        if missing_pdf > 0 and not fix_mode:
            issues.append(f'{missing_pdf} certificates without PDF files')

        if issues:
            self.stdout.write(self.style.ERROR('\n Issues found:'))
            for issue in issues:
                self.stdout.write(f'   - {issue}')
            self.stdout.write(self.style.WARNING('\n   Run with --fix to resolve these issues.\n'))
        else:
            self.stdout.write(self.style.SUCCESS('\n   All checks passed!\n'))
