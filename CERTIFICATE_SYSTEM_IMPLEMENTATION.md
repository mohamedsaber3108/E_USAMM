# CERTIFICATE GENERATION SYSTEM - COMPLETE IMPLEMENTATION

**Feature:** Electronic certificate upon course completion  
**Priority:** High (User Requested)  
**Estimated Time:** 2-3 days  
**Status:** Ready for Implementation

---

## 1. FEATURE REQUIREMENTS

### Core Requirements
1. ✅ Generate PDF certificate on course completion
2. ✅ Fixed design with branding, decorations, badges, trophies
3. ✅ Dynamic user data (name, date, course, achievements)
4. ✅ Motivational congratulatory message
5. ✅ Admin-manageable templates and settings
6. ✅ Unique certificate ID for verification
7. ✅ Email certificate to user automatically
8. ✅ Download certificate from user dashboard
9. ✅ Public verification page (validate certificate authenticity)
10. ✅ Scalable and extensible

### Design Elements (Fixed)
- Platform branding (logo, colors)
- Decorative borders and frames
- Trophy/medal icons
- Achievement badges
- Signature line (platform admin)
- QR code for verification
- Background watermark

### Dynamic Elements
- Learner's full name
- Course title
- Completion date
- Grade/score (if applicable)
- Earned XP
- Certificate ID (unique)
- Motivational message (template-based)

---

## 2. ARCHITECTURE DESIGN

### Database Models

#### Certificate Model
```python
class Certificate(models.Model):
    """Course completion certificate"""
    
    # Relationships
    user = models.ForeignKey(
        'users.User',
        on_delete=models.PROTECT,  # Never delete certificates
        related_name='certificates'
    )
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.PROTECT,
        related_name='certificates'
    )
    template = models.ForeignKey(
        'CertificateTemplate',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    # Certificate Details
    certificate_id = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        editable=False
    )
    issued_date = models.DateTimeField(auto_now_add=True)
    
    # Completion Data
    completion_date = models.DateTimeField()
    final_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Final score percentage (0-100)"
    )
    total_xp_earned = models.IntegerField(default=0)
    time_spent_minutes = models.IntegerField(default=0)
    
    # Certificate File
    pdf_file = models.FileField(
        upload_to='certificates/%Y/%m/',
        blank=True,
        null=True
    )
    
    # Verification
    verification_code = models.CharField(
        max_length=64,
        unique=True,
        editable=False,
        help_text="SHA256 hash for verification"
    )
    is_revoked = models.BooleanField(
        default=False,
        help_text="Revoke certificate if course completion invalid"
    )
    revoked_reason = models.TextField(blank=True)
    revoked_date = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional data: badges earned, milestones, etc."
    )
    
    # Sharing
    is_public = models.BooleanField(
        default=True,
        help_text="Allow verification via public URL"
    )
    share_url = models.URLField(blank=True)
    download_count = models.IntegerField(default=0)
    
    class Meta:
        unique_together = [['user', 'course']]
        ordering = ['-issued_date']
        indexes = [
            models.Index(fields=['certificate_id']),
            models.Index(fields=['verification_code']),
            models.Index(fields=['-issued_date']),
        ]
    
    def __str__(self):
        return f"Certificate {self.certificate_id} - {self.user.get_full_name()}"
    
    def save(self, *args, **kwargs):
        if not self.certificate_id:
            self.certificate_id = self._generate_certificate_id()
        if not self.verification_code:
            self.verification_code = self._generate_verification_code()
        if not self.share_url:
            self.share_url = f"https://eusam.com/verify/{self.verification_code}"
        super().save(*args, **kwargs)
    
    def _generate_certificate_id(self):
        """Generate unique certificate ID"""
        import hashlib
        from django.utils import timezone
        
        # Format: EUSAM-YYYY-XXXXXX
        year = timezone.now().year
        hash_input = f"{self.user.id}-{self.course.id}-{timezone.now().timestamp()}"
        hash_suffix = hashlib.md5(hash_input.encode()).hexdigest()[:6].upper()
        return f"EUSAM-{year}-{hash_suffix}"
    
    def _generate_verification_code(self):
        """Generate SHA256 verification code"""
        import hashlib
        hash_input = f"{self.certificate_id}-{self.user.email}-{self.course.id}"
        return hashlib.sha256(hash_input.encode()).hexdigest()
    
    def revoke(self, reason=""):
        """Revoke certificate"""
        from django.utils import timezone
        self.is_revoked = True
        self.revoked_reason = reason
        self.revoked_date = timezone.now()
        self.save()
```

#### CertificateTemplate Model
```python
class CertificateTemplate(models.Model):
    """Configurable certificate templates"""
    
    ORIENTATION_CHOICES = [
        ('landscape', 'Landscape'),
        ('portrait', 'Portrait'),
    ]
    
    # Template Info
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    
    # Design Settings
    orientation = models.CharField(
        max_length=20,
        choices=ORIENTATION_CHOICES,
        default='landscape'
    )
    background_image = models.ImageField(
        upload_to='certificate_templates/backgrounds/',
        null=True,
        blank=True,
        help_text="Background image (1920x1080 for landscape)"
    )
    logo_image = models.ImageField(
        upload_to='certificate_templates/logos/',
        null=True,
        blank=True
    )
    signature_image = models.ImageField(
        upload_to='certificate_templates/signatures/',
        null=True,
        blank=True,
        help_text="CEO/Platform signature image"
    )
    
    # Colors
    primary_color = models.CharField(
        max_length=7,
        default='#1E40AF',
        help_text="Hex color for primary elements"
    )
    secondary_color = models.CharField(
        max_length=7,
        default='#059669',
        help_text="Hex color for secondary elements"
    )
    text_color = models.CharField(
        max_length=7,
        default='#1F2937',
        help_text="Hex color for body text"
    )
    
    # Text Content
    title_text = models.CharField(
        max_length=200,
        default='Certificate of Completion'
    )
    congratulations_message = models.TextField(
        default='Congratulations! You have successfully completed',
        help_text='Message shown above course title'
    )
    footer_text = models.TextField(
        default='This certificate verifies that the above-named individual has successfully completed the course requirements.',
        help_text='Footer text'
    )
    signature_name = models.CharField(
        max_length=100,
        default='E-USAM Platform',
        help_text='Name shown below signature'
    )
    signature_title = models.CharField(
        max_length=100,
        default='Chief Learning Officer',
        help_text='Title shown below signature name'
    )
    
    # Badge/Trophy Icons
    show_trophy = models.BooleanField(default=True)
    show_badge = models.BooleanField(default=True)
    show_qr_code = models.BooleanField(
        default=True,
        help_text='QR code for verification'
    )
    
    # Font Settings
    title_font_size = models.IntegerField(default=48)
    name_font_size = models.IntegerField(default=36)
    body_font_size = models.IntegerField(default=18)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    usage_count = models.IntegerField(
        default=0,
        help_text='Number of certificates generated with this template'
    )
    
    class Meta:
        ordering = ['-is_default', '-is_active', 'name']
    
    def __str__(self):
        default_tag = " (Default)" if self.is_default else ""
        active_tag = " [Active]" if self.is_active else " [Inactive]"
        return f"{self.name}{default_tag}{active_tag}"
    
    def save(self, *args, **kwargs):
        # Only one default template
        if self.is_default:
            CertificateTemplate.objects.filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)
    
    @classmethod
    def get_default(cls):
        """Get default template"""
        return cls.objects.filter(is_default=True, is_active=True).first() or \
               cls.objects.filter(is_active=True).first()
```

---

## 3. SERVICE IMPLEMENTATION

### CertificateService

**File:** `m:/E-USAM/backend/services/certificate_service.py`

```python
"""
Certificate Generation Service
Generates beautiful PDF certificates with fixed design and dynamic data
"""

import io
import qrcode
from PIL import Image
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from django.core.files.base import ContentFile
from django.conf import settings
from django.utils import timezone
from django.template.loader import render_to_string
import logging

logger = logging.getLogger(__name__)


class CertificateService:
    """Service for generating and managing certificates"""
    
    # Page sizes
    LANDSCAPE = (11 * inch, 8.5 * inch)  # US Letter landscape
    PORTRAIT = (8.5 * inch, 11 * inch)
    
    def __init__(self):
        self._register_fonts()
    
    def _register_fonts(self):
        """Register custom fonts if available"""
        try:
            # Register elegant fonts for certificates
            # These should be added to backend/static/fonts/
            fonts_dir = settings.BASE_DIR / 'static' / 'fonts'
            if fonts_dir.exists():
                pdfmetrics.registerFont(TTFont('Elegant', fonts_dir / 'playfair-display.ttf'))
                pdfmetrics.registerFont(TTFont('Body', fonts_dir / 'lato-regular.ttf'))
        except Exception as e:
            logger.warning(f"Custom fonts not loaded: {e}")
    
    def generate_certificate(self, user, course, enrollment=None):
        """
        Generate certificate for user's course completion
        
        Args:
            user: User instance
            course: Course instance
            enrollment: Optional CourseEnrollment for additional data
        
        Returns:
            Certificate instance
        """
        from api.courses.models import Certificate, CertificateTemplate
        
        # Check if certificate already exists
        certificate, created = Certificate.objects.get_or_create(
            user=user,
            course=course,
            defaults={
                'completion_date': timezone.now(),
                'final_score': enrollment.final_score if enrollment else None,
                'total_xp_earned': self._calculate_xp_earned(user, course),
                'time_spent_minutes': enrollment.time_spent_minutes if enrollment else 0,
                'metadata': self._gather_metadata(user, course, enrollment)
            }
        )
        
        if not created and certificate.pdf_file:
            # Certificate already exists with PDF
            logger.info(f"Certificate already exists: {certificate.certificate_id}")
            return certificate
        
        # Get template
        template = course.certificate_template if hasattr(course, 'certificate_template') \
                   else CertificateTemplate.get_default()
        
        if not template:
            logger.error("No certificate template available")
            return None
        
        certificate.template = template
        
        # Generate PDF
        pdf_content = self._generate_pdf(certificate, template)
        
        # Save PDF file
        filename = f"certificate_{certificate.certificate_id}.pdf"
        certificate.pdf_file.save(filename, ContentFile(pdf_content), save=True)
        
        # Update template usage
        template.usage_count += 1
        template.save()
        
        logger.info(f"Certificate generated: {certificate.certificate_id}")
        return certificate
    
    def _generate_pdf(self, certificate, template):
        """Generate actual PDF content"""
        buffer = io.BytesIO()
        
        # Set page size
        pagesize = self.LANDSCAPE if template.orientation == 'landscape' else self.PORTRAIT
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
                p.drawImage(img, 0, 0, width=width, height=height, preserveAspectRatio=True, mask='auto')
            except Exception as e:
                logger.warning(f"Failed to load background image: {e}")
                # Fallback to white background
                p.setFillColorRGB(1, 1, 1)
                p.rect(0, 0, width, height, fill=1)
        else:
            # White background with subtle gradient effect
            p.setFillColorRGB(0.98, 0.98, 1)  # Very light blue
            p.rect(0, 0, width, height, fill=1)
    
    def _draw_border(self, p, template, width, height):
        """Draw decorative border"""
        p.setStrokeColor(template.primary_color)
        p.setLineWidth(3)
        
        # Outer border
        margin = 0.4 * inch
        p.rect(margin, margin, width - 2*margin, height - 2*margin, fill=0)
        
        # Inner border
        p.setLineWidth(1)
        inner_margin = 0.5 * inch
        p.rect(inner_margin, inner_margin, width - 2*inner_margin, height - 2*inner_margin, fill=0)
        
        # Corner decorations
        corner_size = 0.3 * inch
        p.setFillColor(template.secondary_color)
        for x in [margin, width - margin - corner_size]:
            for y in [margin, height - margin - corner_size]:
                p.circle(x + corner_size/2, y + corner_size/2, corner_size/2, fill=1)
    
    def _draw_logo(self, p, template, width, height):
        """Draw platform logo at top"""
        try:
            img = ImageReader(template.logo_image.path)
            logo_width = 2 * inch
            logo_height = 1 * inch
            x = (width - logo_width) / 2
            y = height - 1.5 * inch
            p.drawImage(img, x, y, width=logo_width, height=logo_height, preserveAspectRatio=True)
        except Exception as e:
            logger.warning(f"Failed to load logo: {e}")
    
    def _draw_trophy(self, p, width, height):
        """Draw trophy icon"""
        # Simple trophy shape
        trophy_x = 1.5 * inch
        trophy_y = height - 2.5 * inch
        p.setFillColorRGB(0.85, 0.65, 0.125)  # Gold color
        
        # Trophy cup
        p.circle(trophy_x, trophy_y, 0.4 * inch, fill=1)
        # Trophy base
        p.rect(trophy_x - 0.3*inch, trophy_y - 0.6*inch, 0.6*inch, 0.2*inch, fill=1)
    
    def _draw_badge(self, p, width, height):
        """Draw achievement badge icon"""
        badge_x = width - 1.5 * inch
        badge_y = height - 2.5 * inch
        p.setFillColorRGB(0.02, 0.59, 0.41)  # Green
        
        # Star badge
        p.star(badge_x, badge_y, 0.4 * inch, 0.2 * inch, 5, fill=1)
    
    def _draw_title(self, p, template, width, height):
        """Draw 'Certificate of Completion' title"""
        p.setFont('Helvetica-Bold', template.title_font_size)
        p.setFillColor(template.primary_color)
        
        title = template.title_text
        text_width = p.stringWidth(title, 'Helvetica-Bold', template.title_font_size)
        x = (width - text_width) / 2
        y = height - 2.5 * inch
        
        p.drawString(x, y, title)
    
    def _draw_message(self, p, template, certificate, width, height):
        """Draw congratulations message"""
        p.setFont('Helvetica', template.body_font_size)
        p.setFillColor(template.text_color)
        
        message = template.congratulations_message
        text_width = p.stringWidth(message, 'Helvetica', template.body_font_size)
        x = (width - text_width) / 2
        y = height - 3.2 * inch
        
        p.drawString(x, y, message)
    
    def _draw_user_name(self, p, template, certificate, width, height):
        """Draw user's name prominently"""
        p.setFont('Helvetica-Bold', template.name_font_size)
        p.setFillColor(template.primary_color)
        
        full_name = certificate.user.get_full_name() or certificate.user.email
        text_width = p.stringWidth(full_name, 'Helvetica-Bold', template.name_font_size)
        x = (width - text_width) / 2
        y = height - 4 * inch
        
        p.drawString(x, y, full_name)
        
        # Underline
        p.setLineWidth(2)
        p.line(x - 0.5*inch, y - 0.1*inch, x + text_width + 0.5*inch, y - 0.1*inch)
    
    def _draw_course_title(self, p, template, certificate, width, height):
        """Draw course title"""
        p.setFont('Helvetica-Bold', 24)
        p.setFillColor(template.secondary_color)
        
        course_title = certificate.course.title
        text_width = p.stringWidth(course_title, 'Helvetica-Bold', 24)
        x = (width - text_width) / 2
        y = height - 4.8 * inch
        
        p.drawString(x, y, course_title)
    
    def _draw_completion_details(self, p, template, certificate, width, height):
        """Draw completion date, score, XP"""
        p.setFont('Helvetica', 14)
        p.setFillColor(template.text_color)
        
        y = height - 5.5 * inch
        center_x = width / 2
        
        # Completion date
        date_str = certificate.completion_date.strftime('%B %d, %Y')
        text = f"Completed on: {date_str}"
        text_width = p.stringWidth(text, 'Helvetica', 14)
        p.drawString(center_x - text_width/2, y, text)
        
        # Score (if available)
        if certificate.final_score:
            y -= 0.3 * inch
            text = f"Final Score: {certificate.final_score}%"
            text_width = p.stringWidth(text, 'Helvetica', 14)
            p.drawString(center_x - text_width/2, y, text)
        
        # XP Earned
        if certificate.total_xp_earned:
            y -= 0.3 * inch
            text = f"XP Earned: {certificate.total_xp_earned}"
            text_width = p.stringWidth(text, 'Helvetica', 14)
            p.drawString(center_x - text_width/2, y, text)
    
    def _draw_signature(self, p, template, width, height):
        """Draw signature image and name"""
        try:
            img = ImageReader(template.signature_image.path)
            sig_width = 2 * inch
            sig_height = 0.8 * inch
            x = width / 2 - sig_width - 1 * inch
            y = 1.8 * inch
            p.drawImage(img, x, y, width=sig_width, height=sig_height, preserveAspectRatio=True)
            
            # Signature line
            p.setLineWidth(1)
            p.line(x, y - 0.1*inch, x + sig_width, y - 0.1*inch)
            
            # Name and title
            p.setFont('Helvetica', 12)
            p.drawCentredString(x + sig_width/2, y - 0.35*inch, template.signature_name)
            p.setFont('Helvetica', 10)
            p.drawCentredString(x + sig_width/2, y - 0.55*inch, template.signature_title)
        except Exception as e:
            logger.warning(f"Failed to load signature: {e}")
    
    def _draw_certificate_id(self, p, certificate, width, height):
        """Draw certificate ID"""
        p.setFont('Helvetica', 10)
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
            qr_img.save(qr_buffer, format='PNG')
            qr_buffer.seek(0)
            
            # Draw on PDF
            qr_size = 1 * inch
            x = width - 2 * inch
            y = 0.8 * inch
            p.drawImage(ImageReader(qr_buffer), x, y, width=qr_size, height=qr_size)
            
            # Label
            p.setFont('Helvetica', 8)
            p.drawCentredString(x + qr_size/2, y - 0.2*inch, "Scan to verify")
        except Exception as e:
            logger.warning(f"Failed to generate QR code: {e}")
    
    def _draw_footer(self, p, template, width, height):
        """Draw footer text"""
        p.setFont('Helvetica', 10)
        p.setFillColorRGB(0.4, 0.4, 0.4)
        
        footer = template.footer_text
        # Wrap text if too long
        max_width = width - 3 * inch
        lines = self._wrap_text(footer, 'Helvetica', 10, max_width, p)
        
        y = 0.6 * inch
        for line in lines:
            text_width = p.stringWidth(line, 'Helvetica', 10)
            x = (width - text_width) / 2
            p.drawString(x, y, line)
            y -= 0.15 * inch
    
    def _wrap_text(self, text, font, size, max_width, canvas_obj):
        """Wrap text to fit within max_width"""
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            if canvas_obj.stringWidth(test_line, font, size) <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines
    
    def _calculate_xp_earned(self, user, course):
        """Calculate total XP earned from course"""
        from api.gamification.models import XPTransaction
        
        xp_total = XPTransaction.objects.filter(
            user=user,
            source_type='course',
            source_id=course.id
        ).aggregate(total=models.Sum('amount'))['total'] or 0
        
        return xp_total
    
    def _gather_metadata(self, user, course, enrollment):
        """Gather additional metadata for certificate"""
        metadata = {
            'badges_earned': [],
            'achievements': [],
            'rank': None,
        }
        
        # Get badges earned during this course
        from api.gamification.models import UserBadge
        badges = UserBadge.objects.filter(
            user=user,
            earned_date__gte=enrollment.enrolled_date if enrollment else timezone.now()
        ).select_related('badge')
        
        metadata['badges_earned'] = [
            {'name': ub.badge.name, 'rarity': ub.badge.rarity}
            for ub in badges
        ]
        
        # Calculate rank in class (top X%)
        if enrollment:
            # Count users with higher scores
            from api.courses.models import CourseEnrollment
            total_completions = CourseEnrollment.objects.filter(
                course=course,
                is_completed=True
            ).count()
            
            if total_completions > 0 and enrollment.final_score:
                higher_scores = CourseEnrollment.objects.filter(
                    course=course,
                    is_completed=True,
                    final_score__gt=enrollment.final_score
                ).count()
                
                rank_percentile = ((total_completions - higher_scores) / total_completions) * 100
                metadata['rank'] = f"Top {int(rank_percentile)}%"
        
        return metadata


# Singleton instance
_certificate_service = None

def get_certificate_service():
    """Get certificate service instance"""
    global _certificate_service
    if _certificate_service is None:
        _certificate_service = CertificateService()
    return _certificate_service
```

---

## 4. INTEGRATION POINTS

### Course Completion Trigger

**File:** `m:/E-USAM/backend/api/courses/views.py`

Update `complete_card` action to generate certificate:

```python
@action(detail=True, methods=['post'])
def complete_card(self, request, pk=None):
    """Mark card as completed"""
    card = self.get_object()
    course = card.section.course
    
    # Mark card complete
    enrollment = CourseEnrollment.objects.get(user=request.user, course=course)
    progress, created = CardProgress.objects.get_or_create(
        user=request.user,
        card=card,
        enrollment=enrollment
    )
    progress.is_completed = True
    progress.completed_date = timezone.now()
    progress.save()
    
    # Check if course is fully completed
    total_cards = Card.objects.filter(section__course=course).count()
    completed_cards = CardProgress.objects.filter(
        user=request.user,
        enrollment=enrollment,
        is_completed=True
    ).count()
    
    if total_cards == completed_cards:
        # Course completed!
        enrollment.is_completed = True
        enrollment.completion_date = timezone.now()
        enrollment.save()
        
        # Generate certificate if course has certificates enabled
        if course.has_certificates:
            from services.certificate_service import get_certificate_service
            certificate_service = get_certificate_service()
            certificate = certificate_service.generate_certificate(
                user=request.user,
                course=course,
                enrollment=enrollment
            )
            
            if certificate:
                # Send certificate email notification
                from services.notification_service import get_notification_service
                notification_service = get_notification_service()
                notification_service.send_certificate_earned(
                    user=request.user,
                    certificate=certificate
                )
                
                logger.info(f"Certificate generated: {certificate.certificate_id}")
        
        # Award completion XP
        from services.gamification_service import get_gamification_service
        gamification_service = get_gamification_service()
        gamification_service.award_xp(
            user=request.user,
            amount=course.completion_xp or 100,
            source='course_completion',
            source_id=course.id,
            description=f"Completed {course.title}"
        )
    
    return Response({
        'message': 'Card completed',
        'course_completed': enrollment.is_completed,
        'progress': f"{completed_cards}/{total_cards}"
    })
```

---

## 5. API ENDPOINTS

### Certificate ViewSet

**File:** `m:/E-USAM/backend/api/courses/views.py`

```python
class CertificateViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for user certificates
    """
    permission_classes = [IsAuthenticated]
    serializer_class = CertificateSerializer
    
    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Certificate.objects.none()
        return Certificate.objects.filter(user=self.request.user, is_revoked=False)
    
    @action(detail=True, methods=['get'], url_path='download')
    def download_certificate(self, request, pk=None):
        """Download certificate PDF"""
        certificate = self.get_object()
        
        if not certificate.pdf_file:
            return Response(
                {'error': 'Certificate PDF not available'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Increment download count
        certificate.download_count += 1
        certificate.save()
        
        # Return file
        response = FileResponse(certificate.pdf_file.open('rb'), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="certificate_{certificate.certificate_id}.pdf"'
        return response
    
    @action(detail=False, methods=['get'], url_path='verify/(?P<verification_code>[^/.]+)')
    def verify_certificate(self, request, verification_code=None):
        """Public endpoint to verify certificate authenticity"""
        try:
            certificate = Certificate.objects.get(
                verification_code=verification_code,
                is_public=True,
                is_revoked=False
            )
            serializer = self.get_serializer(certificate)
            return Response(serializer.data)
        except Certificate.DoesNotExist:
            return Response(
                {'error': 'Certificate not found or has been revoked'},
                status=status.HTTP_404_NOT_FOUND
            )
```

---

## 6. ADMIN INTERFACE

**File:** `m:/E-USAM/backend/api/courses/admin.py`

```python
from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Certificate, CertificateTemplate

@admin.register(Certificate)
class CertificateAdmin(ModelAdmin):
    list_display = ['certificate_id', 'user', 'course', 'issued_date', 'is_revoked', 'download_count']
    list_filter = ['issued_date', 'is_revoked', 'template']
    search_fields = ['certificate_id', 'user__email', 'course__title', 'verification_code']
    readonly_fields = ['certificate_id', 'verification_code', 'issued_date', 'share_url', 'download_count']
    
    fieldsets = (
        ('Certificate Info', {
            'fields': ('certificate_id', 'verification_code', 'issued_date', 'share_url')
        }),
        ('User & Course', {
            'fields': ('user', 'course', 'template')
        }),
        ('Completion Data', {
            'fields': ('completion_date', 'final_score', 'total_xp_earned', 'time_spent_minutes', 'metadata')
        }),
        ('PDF File', {
            'fields': ('pdf_file', 'download_count')
        }),
        ('Verification', {
            'fields': ('is_public', 'is_revoked', 'revoked_reason', 'revoked_date')
        }),
    )
    
    actions = ['revoke_certificates', 'regenerate_certificates']
    
    def revoke_certificates(self, request, queryset):
        """Revoke selected certificates"""
        count = queryset.update(
            is_revoked=True,
            revoked_reason="Revoked by admin",
            revoked_date=timezone.now()
        )
        self.message_user(request, f"{count} certificates revoked")
    revoke_certificates.short_description = "Revoke selected certificates"
    
    def regenerate_certificates(self, request, queryset):
        """Regenerate certificate PDFs"""
        from services.certificate_service import get_certificate_service
        service = get_certificate_service()
        count = 0
        
        for cert in queryset:
            # Delete old PDF
            if cert.pdf_file:
                cert.pdf_file.delete()
            
            # Regenerate
            service.generate_certificate(
                user=cert.user,
                course=cert.course,
                enrollment=CourseEnrollment.objects.filter(user=cert.user, course=cert.course).first()
            )
            count += 1
        
        self.message_user(request, f"{count} certificates regenerated")
    regenerate_certificates.short_description = "Regenerate selected certificates"


@admin.register(CertificateTemplate)
class CertificateTemplateAdmin(ModelAdmin):
    list_display = ['name', 'is_active', 'is_default', 'orientation', 'usage_count', 'updated_at']
    list_filter = ['is_active', 'is_default', 'orientation']
    search_fields = ['name', 'description']
    
    fieldsets = (
        ('Template Info', {
            'fields': ('name', 'description', 'is_active', 'is_default')
        }),
        ('Design Settings', {
            'fields': ('orientation', 'background_image', 'logo_image', 'signature_image')
        }),
        ('Colors', {
            'fields': ('primary_color', 'secondary_color', 'text_color')
        }),
        ('Text Content', {
            'fields': (
                'title_text',
                'congratulations_message',
                'footer_text',
                'signature_name',
                'signature_title'
            )
        }),
        ('Visual Elements', {
            'fields': ('show_trophy', 'show_badge', 'show_qr_code')
        }),
        ('Font Settings', {
            'fields': ('title_font_size', 'name_font_size', 'body_font_size')
        }),
        ('Statistics', {
            'fields': ('usage_count', 'created_at', 'updated_at')
        }),
    )
    
    readonly_fields = ['usage_count', 'created_at', 'updated_at']
    
    actions = ['set_as_default', 'preview_template']
    
    def set_as_default(self, request, queryset):
        """Set selected template as default"""
        if queryset.count() != 1:
            self.message_user(request, "Please select exactly one template", level='ERROR')
            return
        
        CertificateTemplate.objects.update(is_default=False)
        queryset.update(is_default=True)
        self.message_user(request, "Default template updated")
    set_as_default.short_description = "Set as default template"
```

---

## 7. FRONTEND COMPONENTS

### Certificate Display Page

**File:** `m:/E-USAM/frontend/src/pages/MyCertificates.tsx`

```typescript
import React, { useEffect, useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Download, ExternalLink, Award } from 'lucide-react';

interface Certificate {
  id: number;
  certificate_id: string;
  course: {
    id: number;
    title: string;
  };
  issued_date: string;
  completion_date: string;
  final_score: number;
  total_xp_earned: number;
  share_url: string;
  download_count: number;
}

export default function MyCertificates() {
  const [certificates, setCertificates] = useState<Certificate[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchCertificates();
  }, []);

  const fetchCertificates = async () => {
    try {
      const response = await fetch('/api/v1/certificates/', {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
      });
      const data = await response.json();
      setCertificates(data.results || data);
    } catch (error) {
      console.error('Failed to fetch certificates:', error);
    } finally {
      setLoading(false);
    }
  };

  const downloadCertificate = async (certId: number) => {
    try {
      const response = await fetch(`/api/v1/certificates/${certId}/download/`, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
      });
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `certificate_${certId}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (error) {
      console.error('Failed to download certificate:', error);
    }
  };

  if (loading) {
    return <div className="flex justify-center items-center min-h-screen">Loading...</div>;
  }

  return (
    <div className="container mx-auto p-6">
      <div className="mb-8">
        <h1 className="text-3xl font-bold flex items-center gap-2">
          <Award className="w-8 h-8 text-yellow-500" />
          My Certificates
        </h1>
        <p className="text-gray-600 mt-2">
          View and download your earned course completion certificates
        </p>
      </div>

      {certificates.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <Award className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-600">No certificates earned yet</p>
            <p className="text-sm text-gray-400 mt-2">
              Complete courses to earn certificates
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {certificates.map((cert) => (
            <Card key={cert.id} className="hover:shadow-lg transition-shadow">
              <CardHeader>
                <div className="flex items-start justify-between">
                  <Award className="w-12 h-12 text-yellow-500" />
                  <Badge variant="secondary">{cert.certificate_id}</Badge>
                </div>
                <CardTitle className="mt-4">{cert.course.title}</CardTitle>
                <CardDescription>
                  Completed on {new Date(cert.completion_date).toLocaleDateString()}
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-2 mb-4">
                  {cert.final_score && (
                    <div className="flex justify-between text-sm">
                      <span className="text-gray-600">Score:</span>
                      <span className="font-semibold">{cert.final_score}%</span>
                    </div>
                  )}
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">XP Earned:</span>
                    <span className="font-semibold">{cert.total_xp_earned}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-600">Downloads:</span>
                    <span className="font-semibold">{cert.download_count}</span>
                  </div>
                </div>

                <div className="flex gap-2">
                  <Button
                    onClick={() => downloadCertificate(cert.id)}
                    className="flex-1"
                  >
                    <Download className="w-4 h-4 mr-2" />
                    Download
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => window.open(cert.share_url, '_blank')}
                  >
                    <ExternalLink className="w-4 h-4" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
```

---

## 8. DEPENDENCIES

Add to `backend/pyproject.toml`:

```toml
[project]
dependencies = [
    # Existing dependencies...
    "reportlab>=4.0.0",
    "Pillow>=10.0.0",
    "qrcode[pil]>=7.4.0",
]
```

Install:
```bash
cd m:/E-USAM/backend
uv add reportlab Pillow "qrcode[pil]"
```

---

## 9. MIGRATIONS

Create migration:
```bash
cd m:/E-USAM/backend
python manage.py makemigrations courses
python manage.py migrate
```

---

## 10. TESTING PLAN

1. **Unit Tests:** Certificate generation, verification code generation
2. **Integration Tests:** Course completion → certificate generation → email sent
3. **PDF Tests:** Verify PDF structure, visual elements, QR code
4. **Admin Tests:** Template management, certificate regeneration
5. **API Tests:** Download, verify endpoints

---

## 11. SCALABILITY CONSIDERATIONS

1. **Async Generation:** Move PDF generation to background job (RQ/Celery)
2. **Storage:** Use S3 for certificate PDFs (large files)
3. **Caching:** Cache generated certificates (don't regenerate on every download)
4. **CDN:** Serve certificates through CDN for faster downloads
5. **Compression:** Compress PDFs (smaller file sizes)

---

## 12. FUTURE ENHANCEMENTS

1. **Blockchain Verification:** Store certificate hashes on blockchain
2. **Social Sharing:** One-click share to LinkedIn, Twitter
3. **Digital Signatures:** Cryptographic signatures for authenticity
4. **Multiple Languages:** Generate certificates in Arabic, English
5. **Animated Certificates:** HTML5 animated version
6. **Badges Integration:** Show earned badges on certificate
7. **Skills Endorsement:** List skills validated by certificate
8. **Expiry Dates:** Certificates with renewal requirements
9. **Batch Generation:** Generate certificates for all completions
10. **Analytics:** Track certificate views, shares, downloads

---

## 13. IMPLEMENTATION CHECKLIST

### Day 1: Models & Migrations
- [ ] Create Certificate model
- [ ] Create CertificateTemplate model
- [ ] Create migrations
- [ ] Add to admin.py
- [ ] Create default template via migration

### Day 2: Service & PDF Generation
- [ ] Implement CertificateService
- [ ] Create PDF generation logic
- [ ] Add all visual elements (border, logo, trophy, badge)
- [ ] Test PDF output
- [ ] Add QR code generation

### Day 3: Integration & API
- [ ] Integrate with course completion
- [ ] Create API endpoints
- [ ] Add email notification
- [ ] Create frontend component
- [ ] Add verification page
- [ ] Testing

---

**STATUS:** Ready for implementation  
**Effort:** 2-3 days  
**Priority:** High  
**Dependencies:** None (standalone feature)

Start implementation immediately after reading this document.
