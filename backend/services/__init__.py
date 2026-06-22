# Services package
# Use lazy imports to avoid circular dependencies


def get_ai_service():
    """Get AI service instance"""
    from .ai_service import get_ai_service as _get_ai_service

    return _get_ai_service()


def get_certificate_service():
    """Get certificate service instance"""
    from .certificate_service import get_certificate_service as _get_certificate_service

    return _get_certificate_service()


def get_email_service():
    """Get email service instance"""
    from .email_service import get_email_service as _get_email_service

    return _get_email_service()


def get_gamification_service():
    """Get gamification service instance"""
    from .gamification_service import (
        get_gamification_service as _get_gamification_service,
    )

    return _get_gamification_service()


def get_notification_service():
    """Get notification service instance"""
    from .notification_service import (
        get_notification_service as _get_notification_service,
    )

    return _get_notification_service()


# Also export classes for direct use (with lazy imports)
def __getattr__(name):
    """Lazy loading of service classes"""
    if name == "AIService":
        from .ai_service import AIService

        return AIService
    elif name == "CertificateService":
        from .certificate_service import CertificateService

        return CertificateService
    elif name == "GmailEmailService":
        from .email_service import GmailEmailService

        return GmailEmailService
    elif name == "GamificationService":
        from .gamification_service import GamificationService

        return GamificationService
    elif name == "NotificationService":
        from .notification_service import NotificationService

        return NotificationService
    elif name == "PathService":
        from .path_service import PathService

        return PathService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    # Getter functions (recommended way to get service instances)
    "get_ai_service",
    "get_certificate_service",
    "get_email_service",
    "get_gamification_service",
    "get_notification_service",
    # Service classes (lazy loaded)
    "AIService",
    "CertificateService",
    "GmailEmailService",
    "GamificationService",
    "NotificationService",
    "PathService",
]
