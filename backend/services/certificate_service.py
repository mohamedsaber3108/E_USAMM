"""
Certificate Generation Service.

This module provides functionality for generating professional PDF certificates
for course completions. It includes features like:
- Customizable templates with logos, signatures, and backgrounds
- QR code verification links
- Dynamic user and course information
- XP and score tracking
- Badge and achievement metadata

Example usage:
    >>> from services.certificate_service import get_certificate_service
    >>> service = get_certificate_service()
    >>> certificate = service.generate_certificate(user, course, enrollment)
"""

import io
import logging
import qrcode
from typing import TYPE_CHECKING, Optional

from django.core.files.base import ContentFile
from django.db.models import Sum
from django.utils import timezone
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

if TYPE_CHECKING:
    from api.courses.models import (
        Certificate,
        CertificateTemplate,
        Course,
        CourseEnrollment,
    )
    from django.contrib.auth.models import User

logger = logging.getLogger(__name__)


class CertificateService:
    """
    Service for generating and managing PDF certificates.

    This service handles the complete certificate generation workflow including:
    - Creating certificate records in the database
    - Generating PDF documents with customizable templates
    - Adding visual elements like logos, signatures, QR codes
    - Tracking certificate metadata (XP, badges, rankings)

    Attributes:
        LANDSCAPE: Tuple defining landscape page size (11x8.5 inches).
        PORTRAIT: Tuple defining portrait page size (8.5x11 inches).
    """

    # Page sizes
    LANDSCAPE = (11 * inch, 8.5 * inch)  # US Letter landscape
    PORTRAIT = (8.5 * inch, 11 * inch)

    def __init__(self) -> None:
        """Initialize the certificate service."""
        pass

    def generate_certificate(
        self,
        user: "User",
        course: "Course",
        enrollment: Optional["CourseEnrollment"] = None,
    ) -> Optional["Certificate"]:
        """
        Generate a certificate for a user's course completion.

        This method creates or retrieves an existing certificate, generates the PDF
        document using the default template, and saves it to storage.

        Args:
            user: The Django User instance who completed the course.
            course: The Course instance that was completed.
            enrollment: Optional CourseEnrollment instance containing additional
                data like final_score and time_spent_minutes.

        Returns:
            The generated Certificate instance, or None if template is unavailable.

        Example:
            >>> certificate = service.generate_certificate(user, course, enrollment)
            >>> if certificate:
            ...     print(f"Certificate ID: {certificate.certificate_id}")
        """
        from api.courses.models import Certificate, CertificateTemplate
        from services import entitlements

        # P13B-S2-T06: only a NEW certificate needs the grant (an existing one may still get its PDF).
        # Flag entitlements.enforce off (default) does nothing. On, a missing grant raises EntitlementDenied (402);
        # the completion callers catch it, so the course still completes and no certificate is issued.
        # A denial is recorded (api.billing.PendingCertificate) so the certificate is issued when the plan allows.
        if not Certificate.objects.filter(user=user, course=course).exists():
            from api.billing.errors import EntitlementDenied

            try:
                entitlements.enforce(user, "cert.completion")
            except EntitlementDenied as denied:
                from api.billing.pending_certificates import record_denial

                record_denial(user, course, denied.code)
                raise

        # Check if certificate already exists
        certificate, created = Certificate.objects.get_or_create(
            user=user,
            course=course,
            defaults={
                "completion_date": timezone.now(),
                "final_score": getattr(enrollment, 'final_score', None),
                "total_xp_earned": self._calculate_xp_earned(user, course),
                "time_spent_minutes": getattr(enrollment, 'time_spent_minutes', 0) or 0,
                "metadata": self._gather_metadata(user, course, enrollment),
            },
        )

        if not created and certificate.pdf_file:
            # Certificate already exists with PDF
            logger.info(f"Certificate already exists: {certificate.certificate_id}")
            return certificate

        # Get template
        template = CertificateTemplate.get_default()

        if not template:
            logger.error("No certificate template available")
            return certificate  # Return certificate even without PDF

        certificate.template = template

        # Generate PDF (wrapped in try/except so certificate is still usable if PDF fails)
        try:
            pdf_content = self._generate_pdf(certificate, template)

            # Save PDF file
            filename = f"certificate_{certificate.certificate_id}.pdf"
            certificate.pdf_file.save(filename, ContentFile(pdf_content), save=True)

            # Update template usage
            template.usage_count += 1
            template.save(update_fields=["usage_count"])

            logger.info(f"Certificate generated with PDF: {certificate.certificate_id}")
        except Exception as e:
            logger.error(f"PDF generation failed for {certificate.certificate_id}: {e}")
            # Certificate still exists in DB without PDF - can be regenerated later
            logger.info(f"Certificate created without PDF: {certificate.certificate_id}")

        return certificate

    def _generate_pdf(
        self, certificate: "Certificate", template: "CertificateTemplate"
    ) -> bytes:
        """
        Generate the actual PDF content for a certificate.

        This method orchestrates the drawing of all certificate elements
        including background, borders, logos, text, signatures, and QR codes.

        Args:
            certificate: The Certificate instance to generate PDF for.
            template: The CertificateTemplate to use for styling.

        Returns:
            The PDF content as bytes.
        """
        buffer = io.BytesIO()

        # Set page size
        pagesize = (
            self.LANDSCAPE if template.orientation == "landscape" else self.PORTRAIT
        )
        p = canvas.Canvas(buffer, pagesize=pagesize)
        width, height = pagesize

        # Draw background
        self._draw_background(p, template, width, height)

        # Draw border/frame
        self._draw_border(p, template, width, height)

        # Draw logo
        if template.logo_image:
            self._draw_logo(p, template, width, height)

        # Draw trophy/badge icons
        if template.show_trophy:
            self._draw_trophy(p, width, height)
        if template.show_badge:
            self._draw_badge(p, width, height)

        # Draw title
        self._draw_title(p, template, width, height)

        # Draw congratulations message
        self._draw_message(p, template, certificate, width, height)

        # Draw user name (largest, most prominent)
        self._draw_user_name(p, template, certificate, width, height)

        # Draw course title
        self._draw_course_title(p, template, certificate, width, height)

        # Draw completion details
        self._draw_completion_details(p, template, certificate, width, height)

        # Draw signature
        if template.signature_image:
            self._draw_signature(p, template, width, height)

        # Draw certificate ID
        self._draw_certificate_id(p, certificate, width, height)

        # Draw QR code for verification
        if template.show_qr_code:
            self._draw_qr_code(p, certificate, width, height)

        # Draw footer
        self._draw_footer(p, template, width, height)

        # Finalize
        p.showPage()
        p.save()

        pdf_content = buffer.getvalue()
        buffer.close()

        return pdf_content

    def _draw_background(self, p, template, width, height):
        """Draw background (image or color)"""
        if template.background_image:
            try:
                img = ImageReader(template.background_image.path)
                p.drawImage(
                    img,
                    0,
                    0,
                    width=width,
                    height=height,
                    preserveAspectRatio=True,
                    mask="auto",
                )
            except Exception as e:
                logger.warning(f"Failed to load background image: {e}")
                # Fallback to light background
                p.setFillColorRGB(0.98, 0.98, 1)
                p.rect(0, 0, width, height, fill=1)
        else:
            # White background with subtle tint
            p.setFillColorRGB(0.98, 0.98, 1)
            p.rect(0, 0, width, height, fill=1)

    def _draw_border(self, p, template, width, height):
        """Draw decorative border"""
        p.setStrokeColor(HexColor(template.primary_color))
        p.setLineWidth(3)

        # Outer border
        margin = 0.4 * inch
        p.rect(margin, margin, width - 2 * margin, height - 2 * margin, fill=0)

        # Inner border
        p.setLineWidth(1)
        inner_margin = 0.5 * inch
        p.rect(
            inner_margin,
            inner_margin,
            width - 2 * inner_margin,
            height - 2 * inner_margin,
            fill=0,
        )

        # Corner decorations
        corner_size = 0.3 * inch
        p.setFillColor(HexColor(template.secondary_color))
        for x in [margin, width - margin - corner_size]:
            for y in [margin, height - margin - corner_size]:
                p.circle(
                    x + corner_size / 2, y + corner_size / 2, corner_size / 2, fill=1
                )

    def _draw_logo(self, p, template, width, height):
        """Draw platform logo at top"""
        try:
            img = ImageReader(template.logo_image.path)
            logo_width = 2 * inch
            logo_height = 1 * inch
            x = (width - logo_width) / 2
            y = height - 1.5 * inch
            p.drawImage(
                img,
                x,
                y,
                width=logo_width,
                height=logo_height,
                preserveAspectRatio=True,
            )
        except Exception as e:
            logger.warning(f"Failed to load logo: {e}")

    def _draw_trophy(self, p, width, height):
        """Draw trophy icon"""
        trophy_x = 1.5 * inch
        trophy_y = height - 2.5 * inch
        p.setFillColorRGB(0.85, 0.65, 0.125)  # Gold color

        # Trophy cup (circle)
        p.circle(trophy_x, trophy_y, 0.4 * inch, fill=1)
        # Trophy base
        p.rect(
            trophy_x - 0.3 * inch, trophy_y - 0.6 * inch, 0.6 * inch, 0.2 * inch, fill=1
        )

    def _draw_badge(self, p, width, height):
        """Draw achievement badge icon"""
        badge_x = width - 1.5 * inch
        badge_y = height - 2.5 * inch
        p.setFillColorRGB(0.02, 0.59, 0.41)  # Green

        # Star badge (simplified as circle with outline)
        p.circle(badge_x, badge_y, 0.4 * inch, fill=1)
        p.setStrokeColorRGB(1, 0.84, 0)  # Gold outline
        p.setLineWidth(2)
        p.circle(badge_x, badge_y, 0.4 * inch, fill=0)

    def _draw_title(self, p, template, width, height):
        """Draw 'Certificate of Completion' title"""
        p.setFont("Helvetica-Bold", template.title_font_size)
        p.setFillColor(HexColor(template.primary_color))

        title = template.title_text
        text_width = p.stringWidth(title, "Helvetica-Bold", template.title_font_size)
        x = (width - text_width) / 2
        y = height - 2.5 * inch

        p.drawString(x, y, title)

    def _draw_message(self, p, template, certificate, width, height):
        """Draw congratulations message"""
        p.setFont("Helvetica", template.body_font_size)
        p.setFillColor(HexColor(template.text_color))

        message = template.congratulations_message
        text_width = p.stringWidth(message, "Helvetica", template.body_font_size)
        x = (width - text_width) / 2
        y = height - 3.2 * inch

        p.drawString(x, y, message)

    def _draw_user_name(self, p, template, certificate, width, height):
        """Draw user's name prominently"""
        p.setFont("Helvetica-Bold", template.name_font_size)
        p.setFillColor(HexColor(template.primary_color))

        full_name = certificate.user.get_full_name() or certificate.user.email
        text_width = p.stringWidth(full_name, "Helvetica-Bold", template.name_font_size)
        x = (width - text_width) / 2
        y = height - 4 * inch

        p.drawString(x, y, full_name)

        # Underline
        p.setStrokeColor(HexColor(template.primary_color))
        p.setLineWidth(2)
        p.line(
            x - 0.5 * inch, y - 0.1 * inch, x + text_width + 0.5 * inch, y - 0.1 * inch
        )

    def _draw_course_title(self, p, template, certificate, width, height):
        """Draw course title"""
        p.setFont("Helvetica-Bold", 24)
        p.setFillColor(HexColor(template.secondary_color))

        course_title = certificate.course.title
        # Truncate if too long
        if len(course_title) > 60:
            course_title = course_title[:57] + "..."

        text_width = p.stringWidth(course_title, "Helvetica-Bold", 24)
        x = (width - text_width) / 2
        y = height - 4.8 * inch

        p.drawString(x, y, course_title)

    def _draw_completion_details(self, p, template, certificate, width, height):
        """Draw completion date, score, XP"""
        p.setFont("Helvetica", 14)
        p.setFillColor(HexColor(template.text_color))

        y = height - 5.5 * inch
        center_x = width / 2

        # Completion date
        date_str = certificate.completion_date.strftime("%B %d, %Y")
        text = f"Completed on: {date_str}"
        text_width = p.stringWidth(text, "Helvetica", 14)
        p.drawString(center_x - text_width / 2, y, text)

        # Score (if available)
        if certificate.final_score:
            y -= 0.3 * inch
            text = f"Final Score: {certificate.final_score}%"
            text_width = p.stringWidth(text, "Helvetica", 14)
            p.drawString(center_x - text_width / 2, y, text)

        # XP Earned
        if certificate.total_xp_earned:
            y -= 0.3 * inch
            text = f"XP Earned: {certificate.total_xp_earned}"
            text_width = p.stringWidth(text, "Helvetica", 14)
            p.drawString(center_x - text_width / 2, y, text)

    def _draw_signature(self, p, template, width, height):
        """Draw signature image and name"""
        try:
            img = ImageReader(template.signature_image.path)
            sig_width = 2 * inch
            sig_height = 0.8 * inch
            x = width / 2 - sig_width - 1 * inch
            y = 1.8 * inch
            p.drawImage(
                img, x, y, width=sig_width, height=sig_height, preserveAspectRatio=True
            )

            # Signature line
            p.setStrokeColorRGB(0, 0, 0)
            p.setLineWidth(1)
            p.line(x, y - 0.1 * inch, x + sig_width, y - 0.1 * inch)

            # Name and title
            p.setFont("Helvetica", 12)
            p.setFillColorRGB(0, 0, 0)
            p.drawCentredString(
                x + sig_width / 2, y - 0.35 * inch, template.signature_name
            )
            p.setFont("Helvetica", 10)
            p.drawCentredString(
                x + sig_width / 2, y - 0.55 * inch, template.signature_title
            )
        except Exception as e:
            logger.warning(f"Failed to load signature: {e}")

    def _draw_certificate_id(self, p, certificate, width, height):
        """Draw certificate ID"""
        p.setFont("Helvetica", 10)
        p.setFillColorRGB(0.4, 0.4, 0.4)

        text = f"Certificate ID: {certificate.certificate_id}"
        p.drawString(1 * inch, 1 * inch, text)

    def _draw_qr_code(self, p, certificate, width, height):
        """Draw QR code for verification"""
        try:
            # Generate QR code
            qr = qrcode.QRCode(version=1, box_size=10, border=2)
            qr.add_data(certificate.share_url)
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="black", back_color="white")

            # Save to buffer
            qr_buffer = io.BytesIO()
            qr_img.save(qr_buffer, format="PNG")
            qr_buffer.seek(0)

            # Draw on PDF
            qr_size = 1 * inch
            x = width - 2 * inch
            y = 0.8 * inch
            p.drawImage(ImageReader(qr_buffer), x, y, width=qr_size, height=qr_size)

            # Label
            p.setFont("Helvetica", 8)
            p.setFillColorRGB(0.4, 0.4, 0.4)
            p.drawCentredString(x + qr_size / 2, y - 0.2 * inch, "Scan to verify")
        except Exception as e:
            logger.warning(f"Failed to generate QR code: {e}")

    def _draw_footer(self, p, template, width, height):
        """Draw footer text"""
        p.setFont("Helvetica", 10)
        p.setFillColorRGB(0.4, 0.4, 0.4)

        footer = template.footer_text
        # Wrap text if too long
        max_width = width - 3 * inch
        lines = self._wrap_text(footer, "Helvetica", 10, max_width, p)

        y = 0.6 * inch
        for line in lines:
            text_width = p.stringWidth(line, "Helvetica", 10)
            x = (width - text_width) / 2
            p.drawString(x, y, line)
            y -= 0.15 * inch

    def _wrap_text(self, text, font, size, max_width, canvas_obj):
        """Wrap text to fit within max_width"""
        words = text.split()
        lines = []
        current_line = []

        for word in words:
            test_line = " ".join(current_line + [word])
            if canvas_obj.stringWidth(test_line, font, size) <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(" ".join(current_line))
                current_line = [word]

        if current_line:
            lines.append(" ".join(current_line))

        return lines

    def _calculate_xp_earned(self, user, course):
        """Calculate total XP earned from course"""
        from api.gamification.models import XPTransaction

        xp_total = (
            XPTransaction.objects.filter(
                user=user, source="course_completion", source_id=course.id
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        return xp_total

    def _gather_metadata(self, user, course, enrollment):
        """Gather additional metadata for certificate"""
        metadata = {
            "badges_earned": [],
            "achievements": [],
            "rank": None,
        }

        # Get badges earned during this course
        from api.gamification.models import UserBadge

        if enrollment:
            badges = UserBadge.objects.filter(
                user=user, earned_at__gte=enrollment.enrolled_at
            ).select_related("badge")[
                :5
            ]  # Limit to 5 most recent

            metadata["badges_earned"] = [
                {"name": ub.badge.name, "rarity": ub.badge.rarity} for ub in badges
            ]

        # Calculate rank in class (top X%)
        if enrollment and getattr(enrollment, 'points_earned', None):
            from api.courses.models import CourseEnrollment

            total_completions = CourseEnrollment.objects.filter(
                course=course, status='completed'
            ).count()

            if total_completions > 0:
                higher_scores = CourseEnrollment.objects.filter(
                    course=course,
                    status='completed',
                    points_earned__gt=enrollment.points_earned,
                ).count()

                rank_percentile = (
                    (total_completions - higher_scores) / total_completions
                ) * 100
                metadata["rank"] = f"Top {int(rank_percentile)}%"

        return metadata


# Singleton instance
_certificate_service = None


def get_certificate_service() -> CertificateService:
    """
    Get the singleton certificate service instance.

    This function provides access to the shared CertificateService instance,
    creating it on first access.

    Returns:
        The singleton CertificateService instance.

    Example:
        >>> service = get_certificate_service()
        >>> certificate = service.generate_certificate(user, course)
    """
    global _certificate_service
    if _certificate_service is None:
        _certificate_service = CertificateService()
    return _certificate_service
