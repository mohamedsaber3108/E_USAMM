"""
Certificate Engine - Standardized certificate lifecycle management.

Handles certificate generation, verification, revocation, and delivery.
All certificate-related features flow through this engine.

Events emitted:
- certificate.generated
- certificate.verified
- certificate.revoked
- certificate.downloaded
"""

import logging
from .registry import BaseEngine, EngineRegistry
from .event_bus import EventBus

logger = logging.getLogger('engines.certificates')


class CertificateEngine(BaseEngine):
    """
    Centralized certificate management.
    Wraps existing certificate_service and adds event-driven automation.
    """

    name = 'certificates'
    description = 'Unified certificate generation, verification, and delivery'
    version = '1.0.0'

    def setup(self):
        EngineRegistry.register(self)
        EventBus.subscribe('course.completed', self._auto_generate_certificate)

    def _auto_generate_certificate(self, user=None, course=None, enrollment=None, **kwargs):
        """Auto-generate certificate when course is completed."""
        if not user or not course:
            return

        if not getattr(course, 'has_certificates', True):
            return

        try:
            from api.courses.models import Certificate
            from services.certificate_service import get_certificate_service

            # Check if certificate already exists
            existing = Certificate.objects.filter(
                user=user, course=course, is_revoked=False
            ).first()
            if existing:
                logger.debug(f"Certificate already exists for {user.email} - {course.title}")
                return

            cert_service = get_certificate_service()
            certificate = cert_service.generate_certificate(
                user=user,
                course=course,
                enrollment=enrollment
            )

            if certificate:
                logger.info(f"Certificate generated: {certificate.certificate_id}")
                EventBus.emit('certificate.generated', user=user, course=course, certificate=certificate)
            else:
                logger.error(f"Failed to generate certificate for {user.email}, course {course.id}")

        except Exception as e:
            logger.error(f"Certificate auto-generation failed: {e}", exc_info=True)

    def generate(self, user, course, enrollment=None):
        """
        Manually generate a certificate via the engine.
        Returns the certificate object or None.
        """
        try:
            from services.certificate_service import get_certificate_service
            cert_service = get_certificate_service()
            certificate = cert_service.generate_certificate(
                user=user, course=course, enrollment=enrollment
            )
            if certificate:
                EventBus.emit('certificate.generated', user=user, course=course, certificate=certificate)
            return certificate
        except Exception as e:
            logger.error(f"Certificate generation failed: {e}")
            return None

    def verify(self, certificate_id: str) -> dict:
        """
        Verify a certificate by ID.
        Returns dict with verification status and certificate details.
        """
        try:
            from api.courses.models import Certificate
            cert = Certificate.objects.filter(certificate_id=certificate_id).first()

            if not cert:
                return {'valid': False, 'reason': 'Certificate not found'}

            if cert.is_revoked:
                return {'valid': False, 'reason': 'Certificate has been revoked'}

            EventBus.emit('certificate.verified', certificate=cert, certificate_id=certificate_id)

            return {
                'valid': True,
                'user': cert.user.get_full_name(),
                'course': cert.course.title,
                'issued_at': cert.issued_at.isoformat(),
                'certificate_id': cert.certificate_id,
            }
        except Exception as e:
            logger.error(f"Certificate verification failed: {e}")
            return {'valid': False, 'reason': 'Verification failed'}

    def revoke(self, certificate_id: str, reason: str = None) -> bool:
        """
        Revoke a certificate.
        Returns True if successfully revoked.
        """
        try:
            from api.courses.models import Certificate
            cert = Certificate.objects.filter(certificate_id=certificate_id).first()

            if not cert:
                return False

            cert.is_revoked = True
            cert.save(update_fields=['is_revoked'])

            EventBus.emit('certificate.revoked', certificate=cert, reason=reason)
            logger.info(f"Certificate revoked: {certificate_id} (reason: {reason})")
            return True

        except Exception as e:
            logger.error(f"Certificate revocation failed: {e}")
            return False


certificate_engine = CertificateEngine()
