"""
Management command to bulk regenerate certificates.

Useful when:
- Certificate template has been updated
- PDF generation was fixed
- Need to reissue all certificates

Usage:
    python manage.py regenerate_all_certificates
    python manage.py regenerate_all_certificates --template-id 1
    python manage.py regenerate_all_certificates --user user@example.com
    python manage.py regenerate_all_certificates --dry-run
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Bulk regenerate certificates with new template."

    def add_arguments(self, parser):
        parser.add_argument(
            "--template-id",
            type=int,
            help="ID of the template to use for regeneration (default: uses default template)",
        )
        parser.add_argument(
            "--user",
            type=str,
            help="Regenerate certificates only for this user email",
        )
        parser.add_argument(
            "--course-id",
            type=int,
            help="Regenerate certificates only for this course ID",
        )
        parser.add_argument(
            "--valid-only",
            action="store_true",
            default=True,
            help="Only regenerate valid certificates (default: True)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be regenerated without actually doing it",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=0,
            help="Maximum number of certificates to regenerate (0 = no limit)",
        )

    def handle(self, *args, **options):
        template_id = options.get("template_id")
        user_email = options.get("user")
        course_id = options.get("course_id")
        valid_only = options["valid_only"]
        dry_run = options["dry_run"]
        limit = options["limit"]

        self.stdout.write("Certificate Regeneration Tool")
        self.stdout.write("=" * 50)

        if dry_run:
            self.stdout.write(
                self.style.WARNING("DRY RUN - No certificates will be regenerated")
            )

        # Get template
        template = None
        if template_id:
            try:
                from api.courses.models import CertificateTemplate

                template = CertificateTemplate.objects.get(id=template_id)
                self.stdout.write(f"Using template: {template.name}")
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"Template not found: {e}"))
                return

        # Build queryset
        from api.courses.models import Certificate

        queryset = Certificate.objects.select_related(
            "enrollment__user", "enrollment__course", "template"
        )

        if valid_only:
            queryset = queryset.filter(is_valid=True)

        if user_email:
            queryset = queryset.filter(enrollment__user__email=user_email)

        if course_id:
            queryset = queryset.filter(enrollment__course__id=course_id)

        total_count = queryset.count()

        if limit > 0:
            queryset = queryset[:limit]

        self.stdout.write(f"Found {total_count} certificates to process")
        if limit > 0:
            self.stdout.write(f"Limited to: {min(limit, total_count)}")

        if dry_run:
            self._dry_run_preview(queryset)
            return

        # Confirm before proceeding
        self.stdout.write("\nProceeding with regeneration...")

        success_count = 0
        error_count = 0

        for cert in queryset:
            try:
                self._regenerate_certificate(cert, template)
                success_count += 1
                self.stdout.write(f"  ✓ Regenerated: {cert.certificate_id}")
            except Exception as e:
                error_count += 1
                self.stderr.write(f"  ✗ Error for {cert.certificate_id}: {e}")

        # Summary
        self.stdout.write("\n" + "=" * 50)
        self.stdout.write("Regeneration Summary:")
        self.stdout.write(self.style.SUCCESS(f"  Success: {success_count}"))
        if error_count > 0:
            self.stdout.write(self.style.ERROR(f"  Errors: {error_count}"))
        self.stdout.write(self.style.SUCCESS("\nCertificate regeneration complete."))

    def _dry_run_preview(self, queryset):
        """Show preview of what would be regenerated."""
        self.stdout.write("\nCertificates to be regenerated:")
        self.stdout.write("-" * 50)

        for i, cert in enumerate(queryset[:10]):
            self.stdout.write(
                f"  {i+1}. {cert.certificate_id} - "
                f"{cert.enrollment.user.email} - "
                f"{cert.enrollment.course.title}"
            )

        total = queryset.count()
        if total > 10:
            self.stdout.write(f"  ... and {total - 10} more")

        self.stdout.write(f"\nTotal: {total} certificates")

    def _regenerate_certificate(self, certificate, template=None):
        """Regenerate a single certificate PDF."""
        try:
            from services.certificate_service import get_certificate_service

            certificate_service = get_certificate_service()

            # Update template if specified
            if template:
                certificate.template = template
                certificate.save(update_fields=["template"])

            # Regenerate PDF
            pdf_content = certificate_service._generate_pdf(
                certificate, certificate.enrollment.user, certificate.enrollment.course
            )

            if pdf_content:
                from django.core.files.base import ContentFile

                filename = f"certificate_{certificate.certificate_id}.pdf"
                certificate.pdf_file.save(filename, ContentFile(pdf_content), save=True)
            else:
                raise Exception("PDF generation returned empty content")

        except ImportError:
            # Fallback: just update the template if needed
            if template:
                certificate.template = template
                certificate.save(update_fields=["template"])
                logger.info(
                    f"Updated template for certificate {certificate.certificate_id}"
                )
            else:
                logger.warning(
                    "Certificate service not available, skipping PDF generation"
                )
