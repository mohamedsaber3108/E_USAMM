"""
Certificate Service for E-USAM backend.

This module provides certificate generation, PDF creation, and verification
functionality for course completion certificates. It integrates with the
reportlab library for PDF generation and manages certificate templates.

Key Features:
    - Unique certificate ID generation
    - PDF certificate generation with customizable templates
    - Certificate verification for external validation
    - Certificate revocation handling

Example:
    >>> from services.certificate_service import get_certificate_service
    >>> service = get_certificate_service()
    >>> certificate = service.generate_certificate(user, course, enrollment)
    >>> verification = service.verify_certificate('USAM-20260101-ABC123')
"""

import logging
import uuid
from typing import Optional, TYPE_CHECKING, Any
from datetime import datetime
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.utils import timezone

if TYPE_CHECKING:
    from api.courses.models import Certificate, CertificateTemplate, Course, CourseEnrollment
    from api.users.models import User

logger = logging.getLogger(__name__)


class CertificateService:
    """
    Service for managing course completion certificates.

    This service handles the complete lifecycle of certificates including
    generation, PDF creation, verification, and revocation. It uses
    customizable templates and generates unique certificate IDs.

    Attributes:
        certificate_base_url: Base URL for certificate verification links.

    Example:
        >>> service = CertificateService()
        >>> cert_id = service.generate_certificate_id()
        >>> print(cert_id)  # 'USAM-20260122-A1B2C3D4'
    """

    def __init__(self):
        """
        Initialize the certificate service.

        Sets up the certificate base URL from Django settings for use in
        generating verification links.
        """
        self.certificate_base_url = getattr(
            settings, "CERTIFICATE_BASE_URL", "https://usam.com/certificates"
        )

    def generate_certificate_id(self) -> str:
        """
        Generate a unique certificate ID.

        Creates a certificate ID in the format 'USAM-YYYYMMDD-XXXXXXXX'
        where XXXXXXXX is an 8-character uppercase hexadecimal string.

        Returns:
            A unique certificate ID string.

        Example:
            >>> service = CertificateService()
            >>> cert_id = service.generate_certificate_id()
            >>> cert_id
            'USAM-20260122-A1B2C3D4'
        """
        timestamp = datetime.now().strftime("%Y%m%d")
        unique_part = uuid.uuid4().hex[:8].upper()
        return f"USAM-{timestamp}-{unique_part}"

    def get_default_template(self) -> Optional["CertificateTemplate"]:
        """
        Get the default certificate template.

        Retrieves the active default template from the database. Falls back
        to any active template if no default is set.

        Returns:
            CertificateTemplate: The default template instance, or None if
                no active templates exist.
        """
        from api.courses.models import CertificateTemplate

        template = CertificateTemplate.objects.filter(
            is_active=True, is_default=True
        ).first()

        if not template:
            template = CertificateTemplate.objects.filter(is_active=True).first()

        return template

    def generate_certificate(
        self,
        user: "User",
        course: "Course",
        enrollment: "CourseEnrollment",
    ) -> "Certificate":
        """
        Generate a certificate for course completion.

        Creates a new certificate record with a unique ID and generates a PDF
        document. If a certificate already exists for the enrollment, returns
        the existing certificate.

        Args:
            user: The Django User instance who completed the course.
            course: The Course instance that was completed.
            enrollment: The Enrollment record linking the user to the course.

        Returns:
            Certificate: The created or existing Certificate instance.

        Raises:
            No exceptions are raised; errors are logged and the certificate
            is returned without a PDF if PDF generation fails.

        Example:
            >>> service = get_certificate_service()
            >>> cert = service.generate_certificate(user, course, enrollment)
            >>> print(cert.certificate_id)
            'USAM-20260122-A1B2C3D4'
        """
        from api.courses.models import Certificate, CertificateTemplate

        # Check if certificate already exists
        if hasattr(enrollment, "certificate"):
            logger.info(f"Certificate already exists for enrollment {enrollment.id}")
            return enrollment.certificate

        # Get template
        template = self.get_default_template()
        if not template:
            logger.warning("No certificate template found. Creating default.")
            template = self._create_default_template()

        # Generate certificate ID
        certificate_id = self.generate_certificate_id()

        # Create certificate record
        certificate = Certificate.objects.create(
            enrollment=enrollment,
            template=template,
            certificate_id=certificate_id,
        )

        # Generate PDF
        try:
            pdf_content = self._generate_pdf(certificate, user, course)
            if pdf_content:
                # Save PDF file
                filename = f"certificate_{certificate_id}.pdf"
                certificate.pdf_file.save(filename, ContentFile(pdf_content), save=True)
                logger.info(f"Certificate PDF generated: {filename}")
        except Exception as e:
            logger.error(
                f"Failed to generate PDF for certificate {certificate_id}: {e}"
            )

        return certificate

    def _create_default_template(self) -> "CertificateTemplate":
        """
        Create a default certificate template.

        Creates a default template with E-USAM branding if one does not
        already exist. Uses get_or_create to prevent duplicates.

        Returns:
            CertificateTemplate: The default template instance.
        """
        from api.courses.models import CertificateTemplate

        template, created = CertificateTemplate.objects.get_or_create(
            name="Default E-USAM Certificate",
            defaults={
                "is_default": True,
                "is_active": True,
                "orientation": "landscape",
                "primary_color": "#1a365d",
                "secondary_color": "#2c5282",
                "accent_color": "#ed8936",
                "text_color": "#1a202c",
                "title_text": "Certificate of Completion",
                "subtitle_text": "This is to certify that",
                "completion_text": "has successfully completed the course",
                "signature_text": "E-USAM Team",
            },
        )
        return template

    def _generate_pdf(
        self,
        certificate: "Certificate",
        user: "User",
        course: "Course",
    ) -> Optional[bytes]:
        """
        Generate PDF for certificate using reportlab.

        Creates a landscape PDF certificate with customizable template
        styling including colors, borders, and text content.

        Args:
            certificate: The Certificate instance to generate PDF for.
            user: The Django User instance who earned the certificate.
            course: The Course instance that was completed.

        Returns:
            bytes: The PDF content as bytes, or None if generation fails.

        Note:
            Requires reportlab to be installed. Returns None gracefully
            if the library is not available.
        """
        try:
            # Try to use reportlab if available
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.units import inch
            from reportlab.pdfgen import canvas
            from reportlab.lib.colors import HexColor

            buffer = BytesIO()

            # Create canvas
            width, height = landscape(A4)
            c = canvas.Canvas(buffer, pagesize=landscape(A4))

            template = certificate.template

            # Background
            c.setFillColor(HexColor("#ffffff"))
            c.rect(0, 0, width, height, fill=True)

            # Border
            c.setStrokeColor(HexColor(template.primary_color))
            c.setLineWidth(3)
            c.rect(30, 30, width - 60, height - 60, stroke=True)

            # Inner border
            c.setLineWidth(1)
            c.rect(40, 40, width - 80, height - 80, stroke=True)

            # Title
            c.setFillColor(HexColor(template.primary_color))
            c.setFont("Helvetica-Bold", 36)
            c.drawCentredString(width / 2, height - 100, template.title_text)

            # Subtitle
            c.setFont("Helvetica", 16)
            c.setFillColor(HexColor(template.text_color))
            c.drawCentredString(width / 2, height - 140, template.subtitle_text)

            # User name
            c.setFont("Helvetica-Bold", 28)
            c.setFillColor(HexColor(template.accent_color))
            user_name = f"{user.first_name} {user.last_name}".strip() or user.email
            c.drawCentredString(width / 2, height - 190, user_name)

            # Completion text
            c.setFont("Helvetica", 14)
            c.setFillColor(HexColor(template.text_color))
            c.drawCentredString(width / 2, height - 230, template.completion_text)

            # Course name
            c.setFont("Helvetica-Bold", 24)
            c.setFillColor(HexColor(template.secondary_color))
            c.drawCentredString(width / 2, height - 270, course.title)

            # Date
            c.setFont("Helvetica", 12)
            c.setFillColor(HexColor(template.text_color))
            date_str = f"Issued on {certificate.issued_at.strftime('%B %d, %Y')}"
            c.drawCentredString(width / 2, height - 320, date_str)

            # Certificate ID
            c.setFont("Helvetica", 10)
            c.drawCentredString(
                width / 2, height - 350, f"Certificate ID: {certificate.certificate_id}"
            )

            # Signature
            c.setFont("Helvetica-Oblique", 14)
            c.drawCentredString(width / 2, 80, template.signature_text)

            # Verification URL
            c.setFont("Helvetica", 9)
            c.setFillColor(HexColor("#666666"))
            verify_url = (
                f"{self.certificate_base_url}/verify/{certificate.certificate_id}"
            )
            c.drawCentredString(width / 2, 60, f"Verify at: {verify_url}")

            c.save()
            buffer.seek(0)
            return buffer.getvalue()

        except ImportError:
            logger.warning("reportlab not installed. PDF generation skipped.")
            return None
        except Exception as e:
            logger.error(f"Error generating PDF: {e}")
            return None

    def verify_certificate(self, certificate_id: str) -> Optional[dict]:
        """
        Verify a certificate by its ID.

        Looks up a certificate and returns verification data including
        the user name, course title, and issue date. Returns invalid
        status if the certificate has been revoked.

        Args:
            certificate_id: The unique certificate ID string to verify.
                Format: 'USAM-YYYYMMDD-XXXXXXXX'.

        Returns:
            dict: A dictionary containing verification data with keys:
                - 'valid' (bool): Whether the certificate is valid.
                - 'certificate_id' (str): The certificate ID.
                - 'issued_at' (str): ISO formatted issue date.
                - 'user_name' (str): Name of the certificate holder.
                - 'course_title' (str): Title of the completed course.
                - 'completion_date' (str): ISO formatted completion date.
                - 'verification_url' (str): Public verification URL.
            Returns None if the certificate is not found.

        Example:
            >>> service = get_certificate_service()
            >>> result = service.verify_certificate('USAM-20260122-A1B2C3D4')
            >>> if result and result['valid']:
            ...     print(f"Certificate earned by {result['user_name']}")
        """
        from api.courses.models import Certificate

        try:
            certificate = Certificate.objects.select_related(
                "enrollment__user", "enrollment__course", "template"
            ).get(certificate_id=certificate_id)

            if not certificate.is_valid:
                return {
                    "valid": False,
                    "reason": certificate.revoke_reason
                    or "Certificate has been revoked",
                }

            enrollment = certificate.enrollment
            user = enrollment.user
            course = enrollment.course

            return {
                "valid": True,
                "certificate_id": certificate.certificate_id,
                "issued_at": certificate.issued_at.isoformat(),
                "user_name": f"{user.first_name} {user.last_name}".strip()
                or user.email,
                "course_title": course.title,
                "completion_date": (
                    enrollment.completed_at.isoformat()
                    if enrollment.completed_at
                    else None
                ),
                "verification_url": f"{self.certificate_base_url}/verify/{certificate.certificate_id}",
            }

        except Certificate.DoesNotExist:
            return None

    def revoke_certificate(self, certificate_id: str, reason: str) -> bool:
        """
        Revoke a certificate, marking it as invalid.

        Marks a certificate as revoked with a reason. Revoked certificates
        will show as invalid during verification.

        Args:
            certificate_id: The unique certificate ID string to revoke.
                Format: 'USAM-YYYYMMDD-XXXXXXXX'.
            reason: A human-readable explanation for the revocation.
                This will be displayed during verification.

        Returns:
            bool: True if the certificate was successfully revoked,
                False if the certificate was not found.

        Example:
            >>> service = get_certificate_service()
            >>> success = service.revoke_certificate(
            ...     'USAM-20260122-A1B2C3D4',
            ...     'Course completion was fraudulent'
            ... )
            >>> if success:
            ...     print("Certificate revoked successfully")
        """
        from api.courses.models import Certificate

        try:
            certificate = Certificate.objects.get(certificate_id=certificate_id)
            certificate.is_valid = False
            certificate.revoked_at = timezone.now()
            certificate.revoke_reason = reason
            certificate.save(update_fields=["is_valid", "revoked_at", "revoke_reason"])
            logger.info(f"Certificate {certificate_id} revoked: {reason}")
            return True
        except Certificate.DoesNotExist:
            logger.warning(f"Certificate {certificate_id} not found for revocation")
            return False


# Singleton instance
_certificate_service_instance: Optional[CertificateService] = None


def get_certificate_service() -> CertificateService:
    """
    Get the certificate service singleton instance.

    Returns the global CertificateService instance, creating it if
    necessary. Use this function instead of directly instantiating
    CertificateService to ensure consistent state across the application.

    Returns:
        CertificateService: The singleton certificate service instance.

    Example:
        >>> service = get_certificate_service()
        >>> cert = service.generate_certificate(user, course, enrollment)
    """
    global _certificate_service_instance
    if _certificate_service_instance is None:
        _certificate_service_instance = CertificateService()
    return _certificate_service_instance
